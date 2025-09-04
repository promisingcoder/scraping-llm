#!/usr/bin/env python3
"""
Example script demonstrating AI-powered web scraping using GPT-4o

This script shows how to:
1. Set up the AI scraper with OpenAI API key
2. Analyze a target URL to identify patterns
3. Extract data from similar pages automatically
4. Generate robust selectors using AI
"""

import os
import json
from ai_scraper import AIScraper
from utils.logger import setup_logger


def main():
    """Main example function"""
    # Setup logging
    logger = setup_logger('example_ai_scraping')
    logger.info("Starting AI-powered scraping example")
    
    # Configuration
    # Get API key from environment variable for security
    # Create a .env file with: OPENAI_API_KEY=sk-your-actual-key-here
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', 'sk-your-openai-api-key-here')
    TARGET_URL = "https://brazoslandcompany.com/listings/0-to-10-acres/"
    USER_REQUEST = "Extract property listings including price, acreage, location, and description"
    
    # Set environment variable for API key
    os.environ['OPENAI_API_KEY'] = OPENAI_API_KEY
    
    try:
        # Initialize AI scraper
        logger.info("Initializing AI scraper...")
        ai_scraper = AIScraper(
            openai_api_key=OPENAI_API_KEY,
            headless=False  # Set to True for production
        )
        
        print("\n" + "="*80)
        print("AI-POWERED WEB SCRAPING EXAMPLE")
        print("="*80)
        print(f"Target URL: {TARGET_URL}")
        print(f"Request: {USER_REQUEST}")
        print("="*80 + "\n")
        
        # Option 1: Full AI scraping workflow
        print("🤖 Starting full AI scraping workflow...")
        results = ai_scraper.scrape_with_ai(
            target_url=TARGET_URL,
            user_request=USER_REQUEST,
            max_similar_pages=5  # Limit for demo
        )
        
        # Display results
        if results.get('error'):
            print(f"❌ Error: {results['error']}")
        else:
            print("✅ AI scraping completed successfully!\n")
            
            # Display summary
            summary = results.get('summary', {})
            print("📊 SCRAPING SUMMARY:")
            print(f"   • Pages scraped: {summary.get('pages_scraped', 0)}")
            print(f"   • Total data points: {summary.get('total_data_points', 0)}")
            print(f"   • Patterns identified: {summary.get('patterns_identified', 0)}")
            print(f"   • Similar elements found: {summary.get('similar_elements_found', 0)}")
            
            # Display AI analysis
            ai_analysis = results.get('ai_analysis', {})
            print("\n🧠 AI ANALYSIS:")
            print(f"   • Extraction strategy: {ai_analysis.get('extraction_strategy', 'N/A')}")
            
            similar_elements = ai_analysis.get('similar_elements', [])
            if similar_elements:
                # Handle both string and dict elements
                element_strs = []
                for elem in similar_elements[:3]:
                    if isinstance(elem, str):
                        element_strs.append(elem)
                    elif isinstance(elem, dict):
                        element_strs.append(elem.get('description', elem.get('value', str(elem)[:50])))
                    else:
                        element_strs.append(str(elem)[:50])
                print(f"   • Similar elements: {', '.join(element_strs)}")
            
            patterns = ai_analysis.get('patterns', [])
            if patterns:
                # Handle both string and dict patterns
                pattern_strs = []
                for pattern in patterns[:3]:
                    if isinstance(pattern, str):
                        pattern_strs.append(pattern)
                    elif isinstance(pattern, dict):
                        pattern_strs.append(pattern.get('description', pattern.get('value', str(pattern)[:50])))
                    else:
                        pattern_strs.append(str(pattern)[:50])
                print(f"   • Identified patterns: {', '.join(pattern_strs)}")
            
            # Display validated selectors
            validated_selectors = results.get('validated_selectors', [])
            print("\n🎯 VALIDATED SELECTORS:")
            for i, selector in enumerate(validated_selectors[:3], 1):
                print(f"   {i}. {selector.get('name', 'Unnamed')} ({selector.get('type', 'unknown')})")
                print(f"      Selector: {selector.get('selector', 'N/A')[:60]}...")
                print(f"      Robustness: {selector.get('robustness_score', 0):.2f}")
                print(f"      Elements found: {selector.get('found_elements', 0)}")
            
            # Display sample scraped data
            scraped_data = results.get('scraped_data', [])
            print("\n📄 SAMPLE SCRAPED DATA:")
            for i, page_data in enumerate(scraped_data[:2], 1):
                print(f"   Page {i}: {page_data.get('title', 'No title')[:50]}...")
                print(f"   URL: {page_data.get('url', 'N/A')}")
                
                extracted = page_data.get('extracted_data', {})
                for field_name, field_data in extracted.items():
                    if isinstance(field_data, list) and field_data:
                        print(f"   {field_name}: {len(field_data)} items")
                        # Show first item as example
                        if field_data:
                            sample_item = str(field_data[0])[:50]
                            print(f"      Example: {sample_item}...")
                print()
            
            # Save detailed results to file
            output_file = "ai_scraping_results.json"
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=2, ensure_ascii=False, default=str)
            print(f"💾 Detailed results saved to: {output_file}")
        
        print("\n" + "="*80)
        
        # Option 2: Analysis only (for testing)
        print("\n🔍 Running analysis-only mode for comparison...")
        analysis_results = ai_scraper.analyze_page_only(
            target_url=TARGET_URL,
            user_request=USER_REQUEST
        )
        
        if analysis_results.get('error'):
            print(f"❌ Analysis error: {analysis_results['error']}")
        else:
            print("✅ Page analysis completed!")
            print(f"   • Elements found: {analysis_results.get('elements_found', 0)}")
            print(f"   • Similar elements: {len(analysis_results.get('similar_elements', []))}")
            
            # Save analysis results
            analysis_file = "page_analysis_results.json"
            with open(analysis_file, 'w', encoding='utf-8') as f:
                json.dump(analysis_results, f, indent=2, ensure_ascii=False, default=str)
            print(f"💾 Analysis results saved to: {analysis_file}")
    
    except Exception as e:
        logger.error(f"Error in example script: {str(e)}")
        print(f"❌ Error: {str(e)}")
    
    finally:
        # Clean up
        try:
            ai_scraper.close()
        except:
            pass
        print("\n🧹 Cleanup completed")

def demo_simple_usage():
    """Demonstrate simple usage of the AI scraper"""
    print("\n" + "="*60)
    print("SIMPLE USAGE DEMO")
    print("="*60)
    
    # Simple one-liner usage
    ai_scraper = AIScraper(headless=True)
    
    try:
        results = ai_scraper.scrape_with_ai(
            target_url="https://brazoslandcompany.com/listings/0-to-10-acres/",
            user_request="Find property prices and acreage",
            max_similar_pages=3
        )
        
        if not results.get('error'):
            print(f"✅ Found {len(results.get('scraped_data', []))} pages")
            print(f"✅ Extracted {results.get('summary', {}).get('total_data_points', 0)} data points")
        else:
            print(f"❌ Error: {results['error']}")
    
    except Exception as e:
        print(f"❌ Demo error: {str(e)}")
    
    finally:
        ai_scraper.close()


if __name__ == "__main__":
    # Run main example
    main()
    
    # Run simple demo
    demo_simple_usage()
    
    print("\n🎉 AI scraping example completed!")
    print("\nNext steps:")
    print("1. Review the generated JSON files for detailed results")
    print("2. Modify the USER_REQUEST to extract different data")
    print("3. Try different target URLs")
    print("4. Adjust max_similar_pages for larger scraping jobs")
    print("5. Set headless=True for production use")