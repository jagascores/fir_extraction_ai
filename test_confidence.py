#!/usr/bin/env python
"""Test script to validate confidence scoring improvements"""

import json
import sys
from pathlib import Path
from hybrid_engine import process_document

def test_extraction_with_confidence():
    """Test extraction with confidence scores on the sample FIR document"""
    
    pdf_file = "0440 Publish FIR.pdf"
    
    if not Path(pdf_file).exists():
        print(f"❌ Error: {pdf_file} not found in current directory")
        print(f"   Current directory: {Path.cwd()}")
        return False
    
    print(f"\n📄 Testing FIR Extraction with Confidence Scoring")
    print(f"   Document: {pdf_file}")
    print("-" * 60)
    
    try:
        # Process the document
        result = process_document(pdf_file)
        
        if not result.get('success'):
            print(f"❌ Extraction failed: {result.get('error')}")
            return False
        
        # Display results
        print(f"\n✅ Extraction successful!")
        print(f"\n🎯 Overall Confidence Score: {result['confidence_score']:.1%}")
        
        # Display incident summary
        if result.get('incident_summary'):
            summary = result['incident_summary']
            if summary.get('brief_summary'):
                print(f"\n📋 Incident Summary:")
                print(f"   {summary['brief_summary'][:150]}...")
        
        # Display FIR data with confidence
        fir_data = result.get('fir_data', {})
        
        print(f"\n📊 Basic Information (with confidence):")
        basic_info = fir_data.get('basic_information', {})
        for field, data in basic_info.items():
            if isinstance(data, dict) and 'value' in data:
                value = data['value']
                confidence = data['confidence']
                status = "✓" if confidence >= 0.8 else "⚠" if confidence > 0 else "✗"
                if value:
                    print(f"   {status} {field}: {value} [{confidence:.0%}]")
            else:
                # Fallback for old format
                if data:
                    print(f"   • {field}: {data}")
        
        # Display complainant details
        print(f"\n👤 Complainant Details (with confidence):")
        complainant = fir_data.get('complainant_details', {})
        for field, data in complainant.items():
            if isinstance(data, dict) and 'value' in data:
                value = data['value']
                confidence = data['confidence']
                status = "✓" if confidence >= 0.8 else "⚠" if confidence > 0 else "✗"
                if value:
                    print(f"   {status} {field}: {value} [{confidence:.0%}]")
            else:
                if data:
                    print(f"   • {field}: {data}")
        
        # Display field confidence summary
        if result.get('field_confidences'):
            print(f"\n📈 Field Confidence Summary:")
            confidences = result['field_confidences']
            high_conf = sum(1 for c in confidences.values() if c >= 0.8)
            med_conf = sum(1 for c in confidences.values() if 0.6 <= c < 0.8)
            low_conf = sum(1 for c in confidences.values() if 0 < c < 0.6)
            
            print(f"   ✓ High confidence (≥80%): {high_conf}")
            print(f"   ⚠ Medium confidence (60-80%): {med_conf}")
            print(f"   ✗ Low confidence (<60%): {low_conf}")
        
        # Display legal sections
        legal_sections = fir_data.get('legal_sections', {}).get('acts_and_sections', [])
        if legal_sections:
            print(f"\n⚖️  Legal Sections Found: {len(legal_sections)}")
            for section in legal_sections:
                print(f"   • Section {section.get('section')}: {section.get('act')}")
        else:
            print(f"\n⚖️  Legal Sections: None found")
        
        # Display accused information
        accused_list = fir_data.get('accused_information', {}).get('accused_details', [])
        if accused_list:
            print(f"\n👨‍⚖️  Accused Information: {len(accused_list)} accused(s)")
            for i, accused in enumerate(accused_list, 1):
                print(f"   {i}. {accused.get('name', 'Unknown')}")
                if accused.get('address'):
                    print(f"      Address: {accused['address'][:60]}...")
        else:
            print(f"\n👨‍⚖️  Accused Information: None found")
        
        print(f"\n📊 Metadata:")
        metadata = result.get('metadata', {})
        print(f"   Text Length: {metadata.get('text_length', 0)} characters")
        print(f"   Fields Extracted: {metadata.get('fields_extracted', 0)}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error during extraction: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_extraction_with_confidence()
    sys.exit(0 if success else 1)
