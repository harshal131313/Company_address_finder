DEVELOPMENT PROMPTS HISTORY - Company Address Finder (Python)

This file documents the exact sequence of prompts I gave to Grok to build the final "company-address-finder" Python application.

Main Development Conversation: March 29–30, 2026

Key Prompts I Gave (in order):

1. "Create a simpler version that uses ONLY the Google string method and relies on Google's AI overview. Remove Wikipedia, ZoomInfo, PitchBook and all other verification methods."

2. "The script is still not retrieving the correct addresses. I need it to search directly on Google for company addresses and use the results from there."

3. "Switch to Selenium with a real Chrome browser so it can properly access Google’s AI Overview and Knowledge Panels. Make it reliable."

4. "I'm getting a Selenium version compatibility error. Please update the script to automatically detect and support both Selenium 3 and Selenium 4."

5. "Add legal company name resolution first (e.g. for 'Allianz Partners' or 'Pacific Equity Partners'). Find the official/legal name before searching for the address."

6. "In the output CSV, save BOTH the original company name I provided AND the official/legal name found."

7. "Clean the addresses strictly: only include country, postal code, state/province, and street number/address. Remove IP addresses, dirty data, or anything else."

8. "Make the console output professional and suitable for Slack — no casual phrases, no emojis, clean and business-like."

9. "Support two input methods: single company name OR multiple companies from a CSV file."

10. "Set high confidence (85%+) when an address is found from Google AI Overview / Knowledge Panel."

Later refinements (March 30+):
- Fixed Chrome driver & consent screen handling
- Suppressed unnecessary Chrome logs
- Improved address extraction and validation
- Added support for batch processing of large company lists

The final script is a robust, production-ready tool that uses real browser automation to get accurate headquarters addresses with high confidence.

Built entirely through iterative prompting with Grok.
