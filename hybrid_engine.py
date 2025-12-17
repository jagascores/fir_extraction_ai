import logging
from typing import Dict, Any, Optional
from ocr_engine import extract_text
from extractor_rules import extract_known_fields, generate_incident_summary
from nlp_engine import analyze_text, summarize_text
import json

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class HybridFIRProcessor:
    def __init__(self):
        """Initialize the hybrid FIR processing engine"""
        self.confidence_threshold = 0.7
        
    def process_document(self, file_path: str) -> Dict[str, Any]:
        """
        Process FIR document using hybrid approach:
        1. OCR for text extraction
        2. Rule-based extraction for structured fields
        3. NLP for enhanced analysis and summarization
        """
        try:
            logger.info(f"Processing document: {file_path}")
            
            # Step 1: Extract text using OCR
            logger.info("Extracting text using OCR...")
            raw_text = extract_text(file_path)

            if not raw_text or len(raw_text.strip()) < 50:
                logger.warning("Insufficient text extracted from document")
                return {
                    "success": False,
                    "error": "Could not extract sufficient text from document",
                    "extracted_text_length": len(raw_text) if raw_text else 0
                }

            logger.info(f"Extracted {len(raw_text)} characters of text")
            
            # Step 2: Rule-based field extraction
            logger.info("Extracting structured fields using rules...")
            structured_data = extract_known_fields(raw_text)
            
            # Step 3: NLP analysis for enhanced information
            logger.info("Performing NLP analysis...")
            nlp_analysis = analyze_text(raw_text)
            
            # Step 4: Generate comprehensive summary
            logger.info("Generating incident summary...")
            rule_based_summary = generate_incident_summary(structured_data)
            
            # Use NLP summary if available and longer than rule-based
            nlp_summary = nlp_analysis.get('summary', '')
            final_summary = nlp_summary if len(nlp_summary) > len(rule_based_summary) else rule_based_summary
            
            # Step 5: Combine and validate results
            result = self._combine_results(structured_data, nlp_analysis, final_summary, raw_text)
            
            logger.info("Document processing completed successfully")
            return result
            
        except Exception as e:
            logger.error(f"Document processing failed: {e}")
            return {
                "success": False,
                "error": f"Processing failed: {str(e)}",
                "extracted_data": {}
            }
    
    def _combine_results(self, structured_data: Dict[str, Any], 
                        nlp_analysis: Dict[str, Any], 
                        summary: str, 
                        raw_text: str) -> Dict[str, Any]:
        """Combine results from different extraction methods"""
        
        # Extract field confidences before removing metadata
        field_confidences = structured_data.pop('_field_confidences', {})
        
        # Calculate confidence score based on extracted fields
        confidence_score = self._calculate_confidence_with_field_scores(structured_data, field_confidences)
        
        # Enhance structured data with NLP entities
        enhanced_data = structured_data.copy()
        
        # Add NLP-extracted entities if they're not already captured
        entities = nlp_analysis.get('entities', {})
        if entities.get('PERSON') and not enhanced_data.get('complainant_name'):
            # Use first person entity as potential complainant if not found by rules
            enhanced_data['potential_complainant'] = entities['PERSON'][0]
        
        if entities.get('GPE') and not enhanced_data.get('place_of_occurrence'):
            # Use location entities for place of occurrence
            enhanced_data['potential_locations'] = entities['GPE']
        
        if entities.get('DATE') and not enhanced_data.get('fir_date'):
            # Use date entities if FIR date not found
            enhanced_data['potential_dates'] = entities['DATE']
        
        # Get First Information Contents for summary
        first_info_summary = enhanced_data.get('summary', '')
        first_info_content = enhanced_data.get('full_content', '')
        
        # Helper function to safely convert values to strings
        def _safe_str(value):
            if value is None:
                return ''
            if isinstance(value, (int, float)):
                return str(value)
            if isinstance(value, str):
                return value
            return str(value)
        
        # Compile final result with summary at top and field-level confidence
        result = {
            "success": True,
            "confidence_score": round(confidence_score, 2),
            "field_confidences": field_confidences,  # Add field-level confidence
            "extraction_method": self._determine_primary_method(confidence_score),
            "incident_summary": {
                "brief_summary": _safe_str(first_info_summary),
                "full_content": _safe_str(first_info_content)
            },
            "fir_data": {
                "basic_information": {
                    "fir_no": {
                        "value": _safe_str(enhanced_data.get('fir_no', '')),
                        "confidence": round(field_confidences.get('fir_no', 0.0), 2)
                    },
                    "fir_date": {
                        "value": _safe_str(enhanced_data.get('fir_date', '')),
                        "confidence": round(field_confidences.get('fir_date', 0.0), 2)
                    },
                    "fir_time": {
                        "value": _safe_str(enhanced_data.get('fir_time', '')),
                        "confidence": round(field_confidences.get('fir_time', 0.0), 2)
                    },
                    "police_station": {
                        "value": _safe_str(enhanced_data.get('police_station', '')),
                        "confidence": round(field_confidences.get('police_station', 0.0), 2)
                    },
                    "district": {
                        "value": _safe_str(enhanced_data.get('district', '')),
                        "confidence": round(field_confidences.get('district', 0.0), 2)
                    },
                    "year": {
                        "value": _safe_str(enhanced_data.get('year', '')),
                        "confidence": round(field_confidences.get('year', 0.0), 2)
                    }
                },
                "occurrence_details": {
                    "occurrence_date": {
                        "value": _safe_str(enhanced_data.get('occurrence_date', '')),
                        "confidence": round(field_confidences.get('occurrence_date', 0.0), 2)
                    },
                    "occurrence_time": {
                        "value": _safe_str(enhanced_data.get('occurrence_time', '')),
                        "confidence": round(field_confidences.get('occurrence_time', 0.0), 2)
                    },
                    "occurrence_date_from": {
                        "value": _safe_str(enhanced_data.get('occurrence_date_from', '')),
                        "confidence": round(field_confidences.get('occurrence_date_from', 0.0), 2)
                    },
                    "occurrence_date_to": {
                        "value": _safe_str(enhanced_data.get('occurrence_date_to', '')),
                        "confidence": round(field_confidences.get('occurrence_date_to', 0.0), 2)
                    },
                    "occurrence_time_from": {
                        "value": _safe_str(enhanced_data.get('occurrence_time_from', '')),
                        "confidence": round(field_confidences.get('occurrence_time_from', 0.0), 2)
                    },
                    "occurrence_time_to": {
                        "value": _safe_str(enhanced_data.get('occurrence_time_to', '')),
                        "confidence": round(field_confidences.get('occurrence_time_to', 0.0), 2)
                    },
                    "entry_no": {
                        "value": _safe_str(enhanced_data.get('entry_no', '')),
                        "confidence": round(field_confidences.get('entry_no', 0.0), 2)
                    },
                    "day": {
                        "value": _safe_str(enhanced_data.get('day', '')),
                        "confidence": round(field_confidences.get('day', 0.0), 2)
                    },
                    "place_direction_distance": {
                        "value": _safe_str(enhanced_data.get('place_direction_distance', '')),
                        "confidence": round(field_confidences.get('place_direction_distance', 0.0), 2)
                    },
                    "place_address": {
                        "value": _safe_str(enhanced_data.get('place_address', '')),
                        "confidence": round(field_confidences.get('place_address', 0.0), 2)
                    },
                    "information_type": {
                        "value": _safe_str(enhanced_data.get('information_type', '')),
                        "confidence": round(field_confidences.get('information_type', 0.0), 2)
                    }
                },
                "complainant_details": {
                    "name": {
                        "value": _safe_str(enhanced_data.get('complainant_name', '')),
                        "confidence": round(field_confidences.get('complainant_name', 0.0), 2)
                    },
                    "father_husband_name": {
                        "value": _safe_str(enhanced_data.get('complainant_father_name', '')),
                        "confidence": round(field_confidences.get('complainant_father_name', 0.0), 2)
                    },
                    "date_of_birth": {
                        "value": _safe_str(enhanced_data.get('complainant_dob', '')),
                        "confidence": round(field_confidences.get('complainant_dob', 0.0), 2)
                    },
                    "nationality": {
                        "value": _safe_str(enhanced_data.get('complainant_nationality', '')),
                        "confidence": round(field_confidences.get('complainant_nationality', 0.0), 2)
                    },
                    "uid_no": {
                        "value": _safe_str(enhanced_data.get('complainant_uid', '')),
                        "confidence": round(field_confidences.get('complainant_uid', 0.0), 2)
                    },
                    "passport_no": {
                        "value": _safe_str(enhanced_data.get('complainant_passport', '')),
                        "confidence": round(field_confidences.get('complainant_passport', 0.0), 2)
                    },
                    "occupation": {
                        "value": _safe_str(enhanced_data.get('complainant_occupation', '')),
                        "confidence": round(field_confidences.get('complainant_occupation', 0.0), 2)
                    },
                    "phone": {
                        "value": _safe_str(enhanced_data.get('complainant_phone', '')),
                        "confidence": round(field_confidences.get('complainant_phone', 0.0), 2)
                    },
                    "current_address": {
                        "value": _safe_str(enhanced_data.get('current_address', '')),
                        "confidence": round(field_confidences.get('current_address', 0.0), 2)
                    },
                    "permanent_address": {
                        "value": _safe_str(enhanced_data.get('permanent_address', '')),
                        "confidence": round(field_confidences.get('permanent_address', 0.0), 2)
                    }
                },
                "legal_sections": {
                    "acts_and_sections": enhanced_data.get('acts_and_sections', [])
                },
                "accused_information": {
                    "accused_details": enhanced_data.get('accused_details', [])
                },
                "property_details": {
                    "total_value": enhanced_data.get('property_value', '')
                },
                "police_officer_details": enhanced_data.get('police_officer', {
                    "name": "",
                    "rank": "",
                    "number": ""
                }),
                "general_diary": {
                    "date": enhanced_data.get('general_diary_date', ''),
                    "time": enhanced_data.get('general_diary_time', ''),
                    "entry_no": enhanced_data.get('general_diary_entry', '')
                }
            },
            "analysis": {
                "key_entities": entities,
                "key_phrases": nlp_analysis.get('key_phrases', []),
                "sentiment": nlp_analysis.get('sentiment', 'neutral')
            },
            "metadata": {
                "text_length": len(raw_text),
                "fields_extracted": len([v for v in enhanced_data.values() if v]),
                "processing_notes": self._generate_processing_notes(enhanced_data, confidence_score)
            }
        }
        
        return result
    
    def _calculate_confidence(self, structured_data: Dict[str, Any]) -> float:
        """Calculate confidence score based on extracted fields"""
        critical_fields = ['fir_no', 'complainant_name', 'police_station', 'incident_description']
        important_fields = ['fir_date', 'district', 'acts_and_sections', 'accused_details']
        
        critical_score = sum(1 for field in critical_fields if structured_data.get(field))
        important_score = sum(1 for field in important_fields if structured_data.get(field))
        
        # Weight critical fields more heavily
        total_score = (critical_score * 0.7) + (important_score * 0.3)
        max_score = (len(critical_fields) * 0.7) + (len(important_fields) * 0.3)
        
        return min(total_score / max_score, 1.0) if max_score > 0 else 0.0
    
    def _calculate_confidence_with_field_scores(self, structured_data: Dict[str, Any], 
                                                field_confidences: Dict[str, float]) -> float:
        """Calculate overall confidence using field-level confidence scores"""
        if not field_confidences:
            return self._calculate_confidence(structured_data)
        
        # Critical fields with high weight
        critical_fields = ['fir_no', 'complainant_name', 'police_station']
        important_fields = ['fir_date', 'district', 'fir_time']
        
        critical_weight = 0.5
        important_weight = 0.3
        other_weight = 0.2
        
        # Calculate weighted scores
        critical_scores = [field_confidences.get(field, 0.0) for field in critical_fields if field in field_confidences]
        important_scores = [field_confidences.get(field, 0.0) for field in important_fields if field in field_confidences]
        other_scores = [conf for field, conf in field_confidences.items() 
                       if field not in critical_fields and field not in important_fields]
        
        critical_avg = sum(critical_scores) / len(critical_scores) if critical_scores else 0.0
        important_avg = sum(important_scores) / len(important_scores) if important_scores else 0.0
        other_avg = sum(other_scores) / len(other_scores) if other_scores else 0.0
        
        # Calculate overall confidence
        total_confidence = (critical_avg * critical_weight + 
                          important_avg * important_weight + 
                          other_avg * other_weight)
        
        return round(min(total_confidence, 1.0), 2)
    
    def _determine_primary_method(self, confidence_score: float) -> str:
        """Determine which extraction method was most effective"""
        if confidence_score >= 0.8:
            return "rule_based_high_confidence"
        elif confidence_score >= 0.5:
            return "rule_based_medium_confidence"
        else:
            return "nlp_assisted_low_confidence"
    
    def _generate_processing_notes(self, structured_data: Dict[str, Any], confidence_score: float) -> list:
        """Generate processing notes for debugging and quality assessment"""
        notes = []
        
        if confidence_score < 0.5:
            notes.append("Low confidence extraction - manual review recommended")
        
        if not structured_data.get('fir_no'):
            notes.append("FIR number not found - check document quality")
        
        if not structured_data.get('complainant_name'):
            notes.append("Complainant name not extracted - may need manual verification")
        
        if not structured_data.get('incident_description'):
            notes.append("Incident description missing - document may be incomplete")
        
        if len(structured_data.get('acts_and_sections', [])) == 0:
            notes.append("No legal sections identified - verify document completeness")
        
        return notes

# Global processor instance
fir_processor = HybridFIRProcessor()

def process_document(file_path: str) -> Dict[str, Any]:
    """Convenience function for document processing"""
    return fir_processor.process_document(file_path)

def process_document_json(file_path: str) -> str:
    """Process document and return JSON string"""
    result = process_document(file_path)
    return json.dumps(result, indent=2, ensure_ascii=False)
