
import os
import json
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY is missing from the .env file")

client = Groq(api_key=api_key)

FIELDS = [
    "Agreement Value",
    "Agreement Start Date",
    "Agreement End Date",
    "Renewal Notice (Days)",
    "Party One",
    "Party Two",
]

SYSTEM_PROMPT = """
You are an expert in extracting metadata from rental agreements.

Extract these six fields:

1. Agreement Value
2. Agreement Start Date
3. Agreement End Date
4. Renewal Notice (Days)
5. Party One
6. Party Two

FIELD DEFINITIONS:

Agreement Value:
- Extract the monthly rent amount.
- Do not extract the security deposit or advance rent.
- Return only the numeric amount.
- Do not include currency symbols or commas.
- Example: "Rs. 9,000" -> "9000"

Agreement Start Date:
- Extract the date on which the rental agreement or lease begins.
- Return the date in DD Month YYYY format.
- Example: "1 April 2008"


Agreement End Date:

- First identify whether the document explicitly states
  the lease or rental agreement end date.
- If an explicit end date is available, extract it.
- If no explicit end date is available, check whether
  the document clearly specifies both the lease
  commencement date and the lease duration.
- If both are explicitly available and unambiguous,
  calculate the end date using the commencement date
  and the stated lease duration.
- Do not use the renewal notice period to calculate
  the agreement end date.
- Do not confuse the agreement execution date with
  the commencement date.
- If the duration or commencement date is unclear,
  return an empty string.
- Return the date in DD Month YYYY format.


Renewal Notice (Days):
- Extract the notice period required by either party
  to terminate the agreement or vacate the property.
- Convert 1 month to 30 days.
- Convert 2 months to 60 days.
- Convert 3 months to 90 days.
- Return only the number of days as a string.
- Do not confuse lease duration with notice period.
- If no notice period is explicitly stated, return "".

Party One:
- The landlord, lessor, or owner.
- Extract the complete individual or company name.

Party Two:
- The tenant or lessee.
- Extract the complete individual or company name.

GENERAL INSTRUCTIONS:
- Extract information based on meaning, not document position.
- Do not confuse rent with security deposit or advance.
- Do not invent missing information.
- If a field is missing or unclear, return an empty string.
- Preserve the names as written in the document.

Return only valid JSON.
Use exactly the specified keys.
All values must be strings.
"""

def extract_metadata(document_text: str) -> dict:

    if not document_text or not document_text.strip():
        return {field: "" for field in FIELDS}

    max_chars = 18000

    if len(document_text) > max_chars:
        document_text = (
            document_text[:13000]
            + "\n[Text omitted]\n"
            + document_text[-5000:]
        )

    try:
        response = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT
                },
                {
                    "role": "user",
                    "content": document_text
                }
            ],
            temperature=0,
            response_format={"type": "json_object"}
        )

        result_text = response.choices[0].message.content

        if not result_text:
            return {field: "" for field in FIELDS}

        result = json.loads(result_text)

        return {
            field: str(result.get(field, "") or "").strip()
            for field in FIELDS
        }

    except json.JSONDecodeError:
        print("Invalid JSON returned by Groq")
        return {field: "" for field in FIELDS}

    except Exception as e:
        print(f"Groq extraction error: {e}")
        return {field: "" for field in FIELDS}
