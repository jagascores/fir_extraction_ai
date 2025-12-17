#!/usr/bin/env python3
"""Test script to verify the extraction fixes"""

import json
import sys
from hybrid_engine import process_document

def test_extraction():
    """Test extraction with sample FIR document"""
    
    fir_file = "0440 Publish FIR.pdf"
    
    print(f"Testing extraction with: {fir_file}")
    print("=" * 80)
    
    try:
        result = process_document(fir_file)
        
        # Check if result is successful
        if not result.get("success"):
            print(f"❌ Extraction failed: {result.get('error')}")
            return False
        
        print("✅ Extraction successful!")
        print(f"\n📊 Overall Confidence: {result.get('confidence_score', 0) * 100:.1f}%")
        
        # Check basic information
        basic_info = result.get('fir_data', {}).get('basic_information', {})
        
        print("\n📋 Basic Information:")
        for field, data in basic_info.items():
            if isinstance(data, dict):
                value = data.get('value', '')
                confidence = data.get('confidence', 0)
                if value:
                    print(f"  {field}: {value} ({confidence*100:.0f}%)")
            else:
                print(f"  {field}: {data}")
        
        # Check if values are strings (not objects)
        print("\n🔍 Checking data structure...")
        has_object_error = False
        for field, data in basic_info.items():
            if isinstance(data, dict):
                value = data.get('value')
                if isinstance(value, dict):
                    print(f"  ❌ ERROR: {field} value is an object: {value}")
                    has_object_error = True
                elif value == '[object Object]':
                    print(f"  ❌ ERROR: {field} value is '[object Object]'")
                    has_object_error = True
                else:
                    print(f"  ✅ {field}: {type(value).__name__}")
        
        if has_object_error:
            print("\n❌ Data structure has errors!")
            return False
        
        # Pretty print sample of the response
        print("\n📝 Sample Response Structure:")
        sample_result = {
            "success": result.get("success"),
            "confidence_score": result.get("confidence_score"),
            "basic_information_sample": {
                k: v for k, v in list(basic_info.items())[:2]
            }
        }
        print(json.dumps(sample_result, indent=2, ensure_ascii=False))
        
        print("\n✅ All tests passed!")
        return True
        
    except Exception as e:
        print(f"❌ Error during extraction: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_extraction()
    sys.exit(0 if success else 1)
