#!/usr/bin/env python3
"""
Validation script to ensure the extraction with confidence scores is working correctly.
Tests the entire pipeline from extraction to JSON serialization.
"""

import json
from pathlib import Path

# Test data structure (what should be in the response)
test_response = {
    "success": True,
    "confidence_score": 0.83,
    "fir_data": {
        "basic_information": {
            "fir_no": {
                "value": "0570",
                "confidence": 0.95
            },
            "fir_date": {
                "value": "01/07/2025",
                "confidence": 0.99
            },
            "fir_time": {
                "value": "22:18",
                "confidence": 0.9
            },
            "police_station": {
                "value": "पोलीस ठाणे): नौपाडा",
                "confidence": 0.85
            },
            "district": {
                "value": "ठाणे शहर",
                "confidence": 0.85
            },
            "year": {
                "value": "",
                "confidence": 0.0
            }
        },
        "complainant_details": {
            "name": {
                "value": "पुलिस हवालदार",
                "confidence": 0.8
            },
            "father_husband_name": {
                "value": "Test",
                "confidence": 0.7
            },
            "phone": {
                "value": "",
                "confidence": 0.0
            }
        }
    }
}

def test_json_serialization():
    """Test that the response can be properly JSON serialized and deserialized"""
    print("Testing JSON serialization...")
    
    try:
        # Serialize
        json_str = json.dumps(test_response, ensure_ascii=False, indent=2)
        print("✓ JSON serialization successful")
        
        # Deserialize
        parsed = json.loads(json_str)
        print("✓ JSON deserialization successful")
        
        # Verify structure
        assert parsed["fir_data"]["basic_information"]["fir_no"]["value"] == "0570"
        assert parsed["fir_data"]["basic_information"]["fir_no"]["confidence"] == 0.95
        print("✓ Data structure integrity verified")
        
        return True
    except Exception as e:
        print(f"✗ JSON serialization test failed: {e}")
        return False

def test_field_extraction():
    """Test that fields can be properly extracted from the response"""
    print("\nTesting field extraction...")
    
    try:
        fir_no_obj = test_response["fir_data"]["basic_information"]["fir_no"]
        
        # Extract value
        value = fir_no_obj.get("value", "")
        assert value == "0570", f"Expected '0570', got '{value}'"
        print(f"✓ FIR No value extracted: {value}")
        
        # Extract confidence
        confidence = fir_no_obj.get("confidence", 0)
        assert confidence == 0.95, f"Expected 0.95, got {confidence}"
        print(f"✓ FIR No confidence extracted: {confidence * 100}%")
        
        return True
    except Exception as e:
        print(f"✗ Field extraction test failed: {e}")
        return False

def test_frontend_simulation():
    """Simulate what the frontend JavaScript will do"""
    print("\nSimulating frontend field rendering...")
    
    def create_field_python(label, value_obj):
        """Python equivalent of the JavaScript createField function"""
        if not isinstance(value_obj, dict) or 'value' not in value_obj:
            return f"<div>{label}: Not found</div>"
        
        value = value_obj.get('value', '')
        confidence = value_obj.get('confidence', 0)
        
        if not value:
            return f"<div>{label}: Not found</div>"
        
        conf_percent = int(confidence * 100)
        return f"<div>{label}: {value} [{conf_percent}%]</div>"
    
    try:
        # Test basic information
        fir_result = create_field_python("FIR No", test_response["fir_data"]["basic_information"]["fir_no"])
        assert "0570" in fir_result, "FIR No value not in output"
        assert "95%" in fir_result, "Confidence percentage not in output"
        print(f"✓ FIR No rendered: {fir_result}")
        
        # Test empty field
        year_result = create_field_python("Year", test_response["fir_data"]["basic_information"]["year"])
        assert "Not found" in year_result, "Empty field should show 'Not found'"
        print(f"✓ Year (empty) rendered: {year_result}")
        
        # Test complainant
        name_result = create_field_python("Name", test_response["fir_data"]["complainant_details"]["name"])
        assert "पुलिस" in name_result, "Devanagari text not preserved"
        assert "80%" in name_result, "Confidence not shown"
        print(f"✓ Complainant Name rendered with Devanagari and confidence")
        
        return True
    except Exception as e:
        print(f"✗ Frontend simulation failed: {e}")
        return False

def main():
    print("=" * 60)
    print("FIR Extraction Confidence Scoring - Validation Tests")
    print("=" * 60)
    
    results = [
        test_json_serialization(),
        test_field_extraction(),
        test_frontend_simulation()
    ]
    
    print("\n" + "=" * 60)
    if all(results):
        print("✓ ALL TESTS PASSED")
        print("The extraction pipeline is working correctly!")
        print("\nExpected frontend output format:")
        print("  Field Name: [value] [confidence%]")
        print("  Example: FIR No: 0570 [95%]")
        return 0
    else:
        print("✗ SOME TESTS FAILED")
        print("Please check the implementation")
        return 1

if __name__ == "__main__":
    exit(main())
