// Global variables
let currentDocument = null
let extractedData = null

// DOM elements
const fileInput = document.getElementById("fileInput")
const uploadArea = document.getElementById("uploadArea")
const fileInfo = document.getElementById("fileInfo")
const fileName = document.getElementById("fileName")
const removeFile = document.getElementById("removeFile")
const extractBtn = document.getElementById("extractBtn")
const trainBtn = document.getElementById("trainBtn")
const loadingIndicator = document.getElementById("loadingIndicator")
const extractionResults = document.getElementById("extractionResults")
const chatContainer = document.getElementById("chatContainer")
const questionInput = document.getElementById("questionInput")
const askBtn = document.getElementById("askBtn")

// Initialize event listeners
document.addEventListener("DOMContentLoaded", function () {
  initializeEventListeners()
})

function initializeEventListeners() {
  // File input change
  fileInput.addEventListener("change", handleFileSelect)

  // Remove file button
  removeFile.addEventListener("click", clearFile)

  // Extract button
  extractBtn.addEventListener("click", extractDocument)

  // Train button
  trainBtn.addEventListener("click", trainModel)

  // Ask question button
  askBtn.addEventListener("click", askQuestion)

  // Enter key in question input
  questionInput.addEventListener("keypress", function (e) {
    if (e.key === "Enter" && !askBtn.disabled) {
      askQuestion()
    }
  })

  // Drag and drop
  uploadArea.addEventListener("dragover", handleDragOver)
  uploadArea.addEventListener("drop", handleDrop)
}

function handleFileSelect(event) {
  const file = event.target.files[0]
  if (file) {
    processFile(file)
  }
}

function handleDragOver(event) {
  event.preventDefault()
  uploadArea.classList.add("border-blue-400")
}

function handleDrop(event) {
  event.preventDefault()
  uploadArea.classList.remove("border-blue-400")

  const files = event.dataTransfer.files
  if (files.length > 0) {
    const file = files[0]
    if (file.type === "application/pdf") {
      processFile(file)
    } else {
      showError("Please upload a PDF file only.")
    }
  }
}

function processFile(file) {
  if (file.size > 10 * 1024 * 1024) {
    // 10MB limit
    showError("File size must be less than 10MB.")
    return
  }

  if (file.type !== "application/pdf") {
    showError("Please upload a PDF file only.")
    return
  }

  currentDocument = file
  fileName.textContent = file.name
  fileInfo.classList.remove("hidden")
  uploadArea.style.display = "none"

  // Enable buttons
  extractBtn.disabled = false
  trainBtn.disabled = false

  // Clear previous results
  clearResults()
}

function clearFile() {
  currentDocument = null
  extractedData = null
  fileInput.value = ""
  fileInfo.classList.add("hidden")
  uploadArea.style.display = "block"

  // Disable buttons
  extractBtn.disabled = true
  trainBtn.disabled = true
  questionInput.disabled = true
  askBtn.disabled = true

  // Clear results
  clearResults()
  clearChat()
}

function clearResults() {
  extractionResults.innerHTML = `
        <div class="text-center text-gray-500 py-12">
            <i class="fas fa-search text-4xl mb-4"></i>
            <p class="text-lg mb-2">No document processed yet</p>
            <p class="text-sm">Upload and extract a FIR document to see results here</p>
        </div>
    `
}

function clearChat() {
  chatContainer.innerHTML = `
        <div class="text-center text-gray-500 py-8">
            <i class="fas fa-comment-dots text-3xl mb-2"></i>
            <p>Upload a document first, then ask questions about it</p>
        </div>
    `
}

async function extractDocument() {
  if (!currentDocument) return

  showLoading(true)

  const formData = new FormData()
  formData.append("file", currentDocument)

  try {
    const response = await fetch("/extract", {
      method: "POST",
      body: formData,
    })

    const result = await response.json()
    
    // Debug logging
    console.log("Raw extraction result:", result);
    if (result.fir_data) {
      console.log("Basic info:", result.fir_data.basic_information);
      console.log("FIR No object:", result.fir_data.basic_information?.fir_no);
    }

    if (result.success) {
      extractedData = result
      displayExtractionResults(result)
      enableChat()
      showSuccess("Document extracted successfully!")
    } else {
      showError("Extraction failed: " + result.error)
    }
  } catch (error) {
    showError("Error extracting document: " + error.message)
  } finally {
    showLoading(false)
  }
}

async function trainModel() {
  if (!currentDocument) return

  showLoading(true)

  const formData = new FormData()
  formData.append("file", currentDocument)

  try {
    const response = await fetch("/train", {
      method: "POST",
      body: formData,
    })

    const result = await response.json()

    if (result.success) {
      showSuccess("Document processed and added to training dataset!")
      // Display the actual extraction results from training
      if (result.extraction_results) {
        displayExtractionResults(result.extraction_results)
        extractedData = result.extraction_results
        enableChat()
      }
    } else {
      showError("Training failed: " + result.error)
    }
  } catch (error) {
    showError("Error training model: " + error.message)
  } finally {
    showLoading(false)
  }
}

async function askQuestion() {
  const question = questionInput.value.trim()
  if (!question || !extractedData) return

  // Add user message to chat
  addChatMessage(question, "user")
  questionInput.value = ""

  // Show typing indicator
  const typingId = addTypingIndicator()

  try {
    const response = await fetch("/ask", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        question: question,
        document_data: extractedData,
      }),
    })

    const result = await response.json()

    // Remove typing indicator
    removeTypingIndicator(typingId)

    if (result.success) {
      addChatMessage(result.answer, "assistant")
    } else {
      addChatMessage("Sorry, I could not answer that question.", "assistant")
    }
  } catch (error) {
    removeTypingIndicator(typingId)
    addChatMessage("Error processing your question.", "assistant")
  }
}

function displayExtractionResults(data) {
  const firData = data.fir_data
  const analysis = data.analysis
  const metadata = data.metadata

  const html = `
        <div class="fade-in space-y-6">
            <!-- Extraction Summary -->
            <div class="bg-gradient-to-r from-blue-600 to-blue-700 text-white p-5 rounded-lg shadow-md">
                <h3 class="text-lg font-bold mb-3">📋 Incident Summary</h3>
                <p class="text-sm mb-3 leading-relaxed">
                    ${data.incident_summary?.brief_summary || data.incident_summary?.full_content || (typeof data.incident_summary === 'string' ? data.incident_summary : 'No summary available')}
                </p>
                ${data.incident_summary?.full_content ? `<details class="text-sm"><summary class="cursor-pointer font-semibold hover:underline">View Full Details</summary><p class="mt-2 p-3 bg-blue-800 rounded">${data.incident_summary.full_content}</p></details>` : ''}
            </div>

            <!-- Confidence Score -->
            <div class="bg-gradient-to-r from-blue-50 to-purple-50 p-5 rounded-lg border-2 border-blue-200">
                <div class="flex items-center justify-between mb-3">
                    <h3 class="font-bold text-gray-800 text-lg">Overall Extraction Confidence</h3>
                    <div class="flex items-center gap-3">
                        <div class="w-40 bg-gray-300 rounded-full h-3">
                            <div class="bg-gradient-to-r from-blue-500 to-blue-600 h-3 rounded-full" style="width: ${
                              data.confidence_score * 100
                            }%"></div>
                        </div>
                        <span class="text-2xl font-bold text-blue-600">${(
                          data.confidence_score * 100
                        ).toFixed(1)}%</span>
                    </div>
                </div>
                <p class="text-xs text-gray-600">
                    ${getConfidenceMessage(data.confidence_score)}
                </p>
            </div>

            <!-- Basic Information -->
            <div class="bg-white border-l-4 border-blue-600 rounded-lg p-5 shadow-sm">
                <h3 class="font-bold text-gray-800 mb-4 flex items-center text-lg">
                    <i class="fas fa-info-circle mr-2 text-blue-600"></i>
                    Basic Information
                </h3>
                <div class="grid grid-cols-2 gap-4 text-sm">
                    ${(() => {
                        try {
                            return createField("FIR No", firData.basic_information?.fir_no);
                        } catch(e) {
                            console.error("Error in FIR No field:", e);
                            return "<div>Error rendering field</div>";
                        }
                    })()}
                    ${(() => {
                        try {
                            return createField("Date", firData.basic_information?.fir_date);
                        } catch(e) {
                            console.error("Error in Date field:", e);
                            return "<div>Error rendering field</div>";
                        }
                    })()}
                    ${(() => {
                        try {
                            return createField("Time", firData.basic_information?.fir_time);
                        } catch(e) {
                            console.error("Error in Time field:", e);
                            return "<div>Error rendering field</div>";
                        }
                    })()}
                    ${(() => {
                        try {
                            return createField("Police Station", firData.basic_information?.police_station);
                        } catch(e) {
                            console.error("Error in Police Station field:", e);
                            return "<div>Error rendering field</div>";
                        }
                    })()}
                    ${(() => {
                        try {
                            return createField("District", firData.basic_information?.district);
                        } catch(e) {
                            console.error("Error in District field:", e);
                            return "<div>Error rendering field</div>";
                        }
                    })()}
                    ${(() => {
                        try {
                            return createField("Year", firData.basic_information?.year);
                        } catch(e) {
                            console.error("Error in Year field:", e);
                            return "<div>Error rendering field</div>";
                        }
                    })()}
                </div>
            </div>

            <!-- Occurrence Details -->
            <div class="bg-white border-l-4 border-cyan-600 rounded-lg p-5 shadow-sm">
                <h3 class="font-bold text-gray-800 mb-4 flex items-center text-lg">
                    <i class="fas fa-calendar-alt mr-2 text-cyan-600"></i>
                    Occurrence Details
                </h3>
                <div class="grid grid-cols-2 gap-4 text-sm">
                    ${(() => createField("Date", firData.occurrence_details?.occurrence_date))()}
                    ${(() => createField("Time", firData.occurrence_details?.occurrence_time))()}
                    ${(() => createField("Date From", firData.occurrence_details?.occurrence_date_from))()}
                    ${(() => createField("Date To", firData.occurrence_details?.occurrence_date_to))()}
                    ${(() => createField("Time From", firData.occurrence_details?.occurrence_time_from))()}
                    ${(() => createField("Time To", firData.occurrence_details?.occurrence_time_to))()}
                    ${(() => createField("Entry No", firData.occurrence_details?.entry_no))()}
                    ${(() => createField("Day", firData.occurrence_details?.day))()}
                    ${(() => createField("Place/Direction", firData.occurrence_details?.place_direction_distance, true))()}
                    ${(() => createField("Address", firData.occurrence_details?.place_address, true))()}
                </div>
            </div>

            <!-- Complainant Details -->
            <div class="bg-white border-l-4 border-green-600 rounded-lg p-5 shadow-sm">
                <h3 class="font-bold text-gray-800 mb-4 flex items-center text-lg">
                    <i class="fas fa-user mr-2 text-green-600"></i>
                    Complainant Details
                </h3>
                <div class="space-y-3 text-sm">
                    ${(() => createField("Name", firData.complainant_details?.name))()}
                    ${(() => createField("Father/Husband Name", firData.complainant_details?.father_husband_name))()}
                    ${(() => createField("Date of Birth", firData.complainant_details?.date_of_birth))()}
                    ${(() => createField("Phone", firData.complainant_details?.phone))()}
                    ${(() => createField("Occupation", firData.complainant_details?.occupation))()}
                    ${(() => createField("Nationality", firData.complainant_details?.nationality))()}
                    ${(() => createField("UID No", firData.complainant_details?.uid_no))()}
                    ${(() => createField("Passport No", firData.complainant_details?.passport_no))()}
                    ${(() => createField("Current Address", firData.complainant_details?.current_address, true))()}
                    ${(() => createField("Permanent Address", firData.complainant_details?.permanent_address, true))()}
                </div>
            </div>

            <!-- Legal Sections -->
            <div class="bg-white border-l-4 border-red-600 rounded-lg p-5 shadow-sm">
                <h3 class="font-bold text-gray-800 mb-4 flex items-center text-lg">
                    <i class="fas fa-gavel mr-2 text-red-600"></i>
                    Legal Sections
                </h3>
                <div class="space-y-2">
                    ${
                      firData.legal_sections?.acts_and_sections &&
                      firData.legal_sections.acts_and_sections.length > 0
                        ? firData.legal_sections.acts_and_sections
                            .map(
                              (section) => `
                        <div class="bg-red-50 p-3 rounded text-sm border-l-3 border-red-500">
                            <strong class="text-red-700">Section ${section.section}:</strong> 
                            <span class="text-gray-700">${section.act}</span>
                        </div>
                    `
                            )
                            .join("")
                        : '<p class="text-gray-500 text-sm italic">No legal sections found</p>'
                    }
                </div>
            </div>

            <!-- Accused Information -->
            <div class="bg-white border-l-4 border-orange-600 rounded-lg p-5 shadow-sm">
                <h3 class="font-bold text-gray-800 mb-4 flex items-center text-lg">
                    <i class="fas fa-user-times mr-2 text-orange-600"></i>
                    Accused Information
                </h3>
                <div class="space-y-2">
                    ${
                      firData.accused_information?.accused_details &&
                      firData.accused_information.accused_details.length > 0
                        ? firData.accused_information.accused_details
                            .map(
                              (accused, index) => `
                        <div class="bg-orange-50 p-3 rounded border-l-3 border-orange-500">
                            <div class="font-bold text-orange-700">Accused ${index + 1}: ${
                                accused.name
                              }</div>
                            <div class="text-sm text-gray-600 mt-1">
                                <strong>Address:</strong> ${
                                  accused.address || "Not specified"
                                }
                            </div>
                        </div>
                    `
                            )
                            .join("")
                        : '<p class="text-gray-500 text-sm italic">No accused information found</p>'
                    }
                </div>
            </div>

            <!-- Processing Metadata -->
            <div class="bg-gray-50 rounded-lg p-4 text-xs text-gray-600 border border-gray-200">
                <p><strong>Extraction Method:</strong> ${data.extraction_method}</p>
                <p><strong>Text Length:</strong> ${metadata?.text_length || 0} characters</p>
                <p><strong>Fields Extracted:</strong> ${metadata?.fields_extracted || 0}</p>
                ${metadata?.file_size ? `<p><strong>File Size:</strong> ${formatFileSize(metadata.file_size)}</p>` : ''}
            </div>
        </div>
    `

  extractionResults.innerHTML = html
}

function displayTrainingResults(data) {
  const html = `
        <div class="fade-in">
            <div class="bg-green-50 border border-green-200 rounded-lg p-6 text-center">
                <i class="fas fa-check-circle text-green-600 text-4xl mb-4"></i>
                <h3 class="text-lg font-semibold text-green-800 mb-2">Training Data Added Successfully!</h3>
                <p class="text-green-700 mb-4">${data.message}</p>
                <div class="bg-white rounded p-4 text-left">
                    <h4 class="font-medium mb-2">Training Statistics:</h4>
                    <ul class="text-sm space-y-1">
                        <li>• Document ID: ${data.document_id}</li>
                        <li>• Total Training Documents: ${data.total_documents}</li>
                        <li>• Processing Time: ${data.processing_time}s</li>
                    </ul>
                </div>
            </div>
        </div>
    `

  extractionResults.innerHTML = html
}

function createField(label, valueObj, isLong = false) {
  // Handle both old string format and new object format with confidence
  let value = '';
  let confidence = null;

  // Debug logging
  if (label === "FIR No") {
    console.log(`createField called for ${label}:`, valueObj, typeof valueObj);
  }

  // Extract value and confidence from various formats
  if (valueObj === null || valueObj === undefined) {
    value = '';
  } else if (typeof valueObj === 'object') {
    if ('value' in valueObj) {
      const val = valueObj.value;
      if (val === null || val === undefined) {
        value = '';
      } else if (typeof val === 'string' || typeof val === 'number') {
        value = String(val).trim();
      } else if (typeof val === 'object') {
        value = JSON.stringify(val);
      } else {
        value = String(val).trim();
      }
      confidence = valueObj.confidence || null;
    } else {
      // If no 'value' key, treat the object as the value
      value = JSON.stringify(valueObj);
    }
  } else {
    value = String(valueObj || '').trim();
  }
  
  // Return "Not found" if no value
  if (!value || value === '' || value === 'undefined') {
    return "<div class=''><span class='font-medium text-gray-600'>" + label + ":</span><span class='text-gray-400 ml-2'>Not found</span></div>";
  }

  const displayValue =
    isLong && value.length > 100 ? value.substring(0, 100) + "..." : value;
  
  // Determine color based on confidence
  let confidenceColor = "bg-gray-100";
  let confidenceTextColor = "text-gray-600";
  let barColor = "bg-gray-400";
  
  if (confidence !== null && confidence > 0) {
    if (confidence >= 0.8) {
      confidenceColor = "bg-green-100";
      confidenceTextColor = "text-green-700";
      barColor = "bg-green-500";
    } else if (confidence >= 0.6) {
      confidenceColor = "bg-yellow-100";
      confidenceTextColor = "text-yellow-700";
      barColor = "bg-yellow-500";
    } else if (confidence > 0) {
      confidenceColor = "bg-orange-100";
      confidenceTextColor = "text-orange-700";
      barColor = "bg-orange-500";
    }
  } else if (confidence === 0) {
    confidenceColor = "bg-red-100";
    confidenceTextColor = "text-red-700";
    barColor = "bg-red-500";
  }

  let html = "<div class=''>";
  html += "<div class='flex items-start justify-between gap-3'>";
  html += "<div class='flex-1'>";
  html += "<div class='font-medium text-gray-700'>" + label + "</div>";
  html += "<div class='text-gray-800 text-sm mt-1'>" + displayValue + "</div>";
  html += "</div>";
  
  if (confidence !== null) {
    const confidencePercent = (confidence * 100).toFixed(0);
    html += "<div class='flex items-center gap-2 flex-shrink-0 mt-1'>";
    html += "<div class='w-16 bg-gray-300 rounded-full h-2'>";
    html += "<div class='" + barColor + " h-2 rounded-full transition-all' style='width: " + confidencePercent + "%'></div>";
    html += "</div>";
    html += "<span class='text-xs " + confidenceTextColor + " " + confidenceColor + " px-2 py-1 rounded font-semibold whitespace-nowrap'>";
    html += confidencePercent + "%";
    html += "</span>";
    html += "</div>";
  }
  
  html += "</div>";
  html += "</div>";

  return html;
}

function enableChat() {
  questionInput.disabled = false
  askBtn.disabled = false

  // Clear initial message and add welcome message
  chatContainer.innerHTML = ""
  addChatMessage(
    "Hi! I've analyzed your FIR document. You can now ask me questions about it.",
    "assistant"
  )
}

function addChatMessage(message, sender) {
  const messageDiv = document.createElement("div")
  messageDiv.className = `mb-4 ${
    sender === "user" ? "text-right" : "text-left"
  }`

  const isUser = sender === "user"
  const bgColor = isUser
    ? "bg-blue-600 text-white"
    : "bg-gray-200 text-gray-800"
  const alignment = isUser ? "ml-auto" : "mr-auto"

  messageDiv.innerHTML = `
        <div class="inline-block max-w-xs lg:max-w-md px-4 py-2 rounded-lg ${bgColor} ${alignment}">
            <div class="flex items-start">
                ${!isUser ? '<i class="fas fa-robot mr-2 mt-1"></i>' : ""}
                <div class="text-sm">${message}</div>
            </div>
        </div>
    `

  chatContainer.appendChild(messageDiv)
  chatContainer.scrollTop = chatContainer.scrollHeight
}

function addTypingIndicator() {
  const typingDiv = document.createElement("div")
  typingDiv.className = "mb-4 text-left typing-indicator"
  typingDiv.innerHTML = `
        <div class="inline-block max-w-xs px-4 py-2 rounded-lg bg-gray-200 text-gray-800">
            <div class="flex items-center">
                <i class="fas fa-robot mr-2"></i>
                <div class="typing-dots">
                    <span></span>
                    <span></span>
                    <span></span>
                </div>
            </div>
        </div>
    `

  chatContainer.appendChild(typingDiv)
  chatContainer.scrollTop = chatContainer.scrollHeight

  return typingDiv
}

function removeTypingIndicator(typingElement) {
  if (typingElement && typingElement.parentNode) {
    typingElement.parentNode.removeChild(typingElement)
  }
}

function showLoading(show) {
  if (show) {
    loadingIndicator.classList.add("show")
    extractBtn.disabled = true
    trainBtn.disabled = true
  } else {
    loadingIndicator.classList.remove("show")
    extractBtn.disabled = false
    trainBtn.disabled = false
  }
}

function showSuccess(message) {
  showNotification(message, "success")
}

function showError(message) {
  showNotification(message, "error")
}

function getConfidenceMessage(confidence) {
  if (confidence >= 0.9) return "Excellent extraction quality - high confidence in results";
  if (confidence >= 0.8) return "Good extraction quality - most fields extracted accurately";
  if (confidence >= 0.7) return "Fair extraction quality - some fields may need verification";
  if (confidence >= 0.5) return "Moderate extraction quality - manual review recommended";
  return "Low extraction quality - significant manual verification required";
}

function showNotification(message, type) {
  const notification = document.createElement("div")
  notification.className = `fixed top-4 right-4 px-6 py-3 rounded-lg shadow-lg z-50 ${
    type === "success" ? "bg-green-600 text-white" : "bg-red-600 text-white"
  }`
  notification.innerHTML = `
        <div class="flex items-center">
            <i class="fas ${
              type === "success" ? "fa-check-circle" : "fa-exclamation-circle"
            } mr-2"></i>
            ${message}
        </div>
    `

  document.body.appendChild(notification)

  setTimeout(() => {
    notification.remove()
  }, 5000)
}

function formatFileSize(bytes) {
  if (bytes === 0) return "0 Bytes"
  const k = 1024
  const sizes = ["Bytes", "KB", "MB", "GB"]
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + " " + sizes[i]
}

// Add CSS for typing animation
const style = document.createElement("style")
style.textContent = `
    .typing-dots {
        display: inline-flex;
        align-items: center;
    }

    .typing-dots span {
        height: 4px;
        width: 4px;
        background-color: #6b7280;
        border-radius: 50%;
        display: inline-block;
        margin: 0 1px;
        animation: typing 1.4s infinite ease-in-out;
    }

    .typing-dots span:nth-child(1) {
        animation-delay: -0.32s;
    }

    .typing-dots span:nth-child(2) {
        animation-delay: -0.16s;
    }

    @keyframes typing {
        0%, 80%, 100% {
            transform: scale(0.8);
            opacity: 0.5;
        }
        40% {
            transform: scale(1);
            opacity: 1;
        }
    }
`
document.head.appendChild(style)
