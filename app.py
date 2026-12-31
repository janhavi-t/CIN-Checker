
from flask import Flask, render_template, request, jsonify
import re
import os
import requests
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

FILESURE_API_KEY = os.getenv("FILESURE_API_KEY")
FILESURE_BASE_URL = "https://api.filesure.in/v1"

def fetch_filesure_record(identifier, identifier_type):
    if not FILESURE_API_KEY:
        return {
            "success": False,
            "message": "API key is not configured."
        }

    try:
        response = requests.get(
            f"{FILESURE_BASE_URL}/companies/{identifier}",
            headers={
                "x-api-key": FILESURE_API_KEY
            },
            params={
                "idType": "llpin" if identifier_type == "LLPIN" else "cin"
            },
            timeout=10
        )

        response.raise_for_status()

        data = response.json()
        

        return {
            "success": True,
            "data": data
        }
    except requests.exceptions.Timeout:
        return {
            "success": False,
            "message": "FileSure API request timed out."
        }

    except requests.exceptions.RequestException:
        return {
            "success": False,
            "message": "FileSure API is currently unavailable."
        }

    except ValueError:
        return {
            "success": False,
            "message": "FileSure returned an invalid response."
        }

app = Flask(__name__)

# Maximum request size: 1 MB
app.config["MAX_CONTENT_LENGTH"] = 1 * 1024 * 1024


# CIN state and territory codes
STATE_CODES = {
    "AN": "Andaman and Nicobar Islands",
    "AP": "Andhra Pradesh",
    "AR": "Arunachal Pradesh",
    "AS": "Assam",
    "BR": "Bihar",
    "CH": "Chandigarh",
    "CG": "Chhattisgarh",
    "DD": "Daman and Diu",
    "DH": "Dadra and Nagar Haveli",
    "DL": "Delhi",
    "GA": "Goa",
    "GJ": "Gujarat",
    "HR": "Haryana",
    "HP": "Himachal Pradesh",
    "JK": "Jammu and Kashmir",
    "JH": "Jharkhand",
    "KA": "Karnataka",
    "KL": "Kerala",
    "LA": "Ladakh",
    "LD": "Lakshadweep",
    "MP": "Madhya Pradesh",
    "MH": "Maharashtra",
    "MN": "Manipur",
    "ML": "Meghalaya",
    "MZ": "Mizoram",
    "NL": "Nagaland",
    "OD": "Odisha",
    "PY": "Puducherry",
    "PB": "Punjab",
    "RJ": "Rajasthan",
    "SK": "Sikkim",
    "TN": "Tamil Nadu",
    "TS": "Telangana",
    "TR": "Tripura",
    "UP": "Uttar Pradesh",
    "UK": "Uttarakhand",
    "WB": "West Bengal"
}


# CIN company-type codes
COMPANY_TYPES = {
    "PLC": "Public Limited Company",
    "PTC": "Private Limited Company",
    "OPC": "One Person Company",
    "NPL": "Not-for-Profit Company",
    "GOI": "Union Government Company",
    "SGC": "State Government Company",
    "FLC": "Foreign Company - Public Limited",
    "FTC": "Foreign Company - Private Limited",
    "ULL": "Public Company with Unlimited Liability",
    "ULT": "Private Company with Unlimited Liability",
    "GAP": "General Association - Public",
    "GAT": "General Association - Private"
}


def validate_identifier(identifier):

    identifier = identifier.strip().upper()

    cin_pattern = (
        r"^[LU][0-9]{5}[A-Z]{2}[0-9]{4}[A-Z]{3}[0-9]{6}$"
    )

    llpin_pattern = r"^[A-Z]{3}-[0-9]{4}$"

    # CIN validation
    if re.fullmatch(cin_pattern, identifier):

        state_code = identifier[6:8]
        company_code = identifier[12:15]
        year = int(identifier[8:12])

        warnings = []

        state = STATE_CODES.get(state_code)
        company_type = COMPANY_TYPES.get(company_code)

        if state is None:
            warnings.append("Unrecognised state code.")

        if company_type is None:
            warnings.append("Unrecognised company type code.")

        if year > datetime.now().year:
            warnings.append(
                "Incorporation year is in the future."
            )

        return {
            "identifier": identifier,
            "type": "CIN",
            "valid": True,
            "status": "Valid format",
            "warnings": warnings,
            "details": {
                "listing_status": (
                    "Listed" if identifier[0] == "L"
                    else "Unlisted"
                ),
                "industry_code": identifier[1:6],
                "state_code": state_code,
                "state": state or "Unknown state code",
                "incorporation_year": str(year),
                "company_type_code": company_code,
                "company_type": (
                    company_type or "Unknown company type"
                ),
                "registration_number": identifier[15:21]
            }
        }

    # LLPIN validation
    if re.fullmatch(llpin_pattern, identifier):

        return {
            "identifier": identifier,
            "type": "LLPIN",
            "valid": True,
            "status": "Valid format",
            "warnings": [],
            "details": {
                "entity_type": "Limited Liability Partnership",
                "registry_verification": "Not performed"
            }
        }

    # Invalid CIN diagnostics
    if len(identifier) == 21:

        if identifier[0] not in ("L", "U"):
            error_message = (
                "Invalid CIN: first character must be L or U."
            )

        elif not identifier[1:6].isdigit():
            error_message = (
                "Invalid CIN: industry code must contain 5 digits."
            )

        elif not identifier[6:8].isalpha():
            error_message = (
                "Invalid CIN: state code must contain 2 letters."
            )

        elif not identifier[8:12].isdigit():
            error_message = (
                "Invalid CIN: incorporation year must contain 4 digits."
            )

        elif not identifier[12:15].isalpha():
            error_message = (
                "Invalid CIN: company type must contain 3 letters."
            )

        elif not identifier[15:21].isdigit():
            error_message = (
                "Invalid CIN: registration number must contain 6 digits."
            )

        else:
            error_message = (
                "Invalid CIN: unsupported identifier structure."
            )

    # LLPIN missing hyphen
    elif (
        len(identifier) in (7, 8)
        and "-" not in identifier
        and identifier[:3].isalpha()
    ):
        error_message = (
            "Invalid LLPIN: expected a hyphen between letters and digits."
        )

    # Incorrect identifier length
    elif len(identifier) not in (8, 21):
        error_message = (
            "Invalid identifier length. Expected 21 characters for CIN "
            "or 8 characters for LLPIN."
        )

    # Other LLPIN errors
    else:
        error_message = (
            "Invalid identifier format. Expected 3 letters, a hyphen, "
            "and 4 digits for LLPIN."
        )

    return {
        "identifier": identifier,
        "type": "Unknown",
        "valid": False,
        "status": "Invalid format",
        "warnings": [],
        "details": {
            "message": error_message
        }
    }


# Homepage
@app.route("/")
def home():
    return render_template("index.html")


# Batch validation API
@app.route("/validate", methods=["POST"])
def validate():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "message": "Invalid request data. Please send JSON."
        }), 400

    identifiers = data.get("identifiers")

    if not isinstance(identifiers, list):
        return jsonify({
            "success": False,
            "message": "Identifiers must be provided as a list."
        }), 400

    if len(identifiers) > 500:
        return jsonify({
            "success": False,
            "message": "Maximum 500 identifiers allowed per request."
        }), 400

    # Check data types before using string operations
    if any(not isinstance(item, str) for item in identifiers):
        return jsonify({
            "success": False,
            "message": "Every identifier must be text."
        }), 400

    # Check individual identifier length
    if any(len(item.strip()) > 50 for item in identifiers):
        return jsonify({
            "success": False,
            "message": "Each identifier must not exceed 50 characters."
        }), 400

    # Normalise and remove blank entries
    identifiers = [
        item.strip().upper()
        for item in identifiers
        if item.strip()
    ]

    if not identifiers:
        return jsonify({
            "success": False,
            "message": "Please enter at least one identifier."
        }), 400

    results = []
    seen = set()

    for identifier in identifiers:
        result = validate_identifier(identifier)

        result["duplicate"] = identifier in seen
        seen.add(identifier)

        if result["valid"]:
            api_result = fetch_filesure_record(
                identifier,
                result["type"]
            )

            if api_result["success"]:
                result["registry_verification"] = {
                    "status": "Response received",
                    "data": api_result["data"]
                }
            else:
                result["registry_verification"] = {
                    "status": "Unavailable",
                    "message": api_result["message"]
                }

        results.append(result)

    valid_count = sum(
        1 for item in results if item["valid"]
    )

    invalid_count = len(results) - valid_count

    duplicate_count = sum(
        1 for item in results if item["duplicate"]
    )

    return jsonify({
        "success": True,
        "summary": {
            "total": len(results),
            "valid": valid_count,
            "invalid": invalid_count,
            "duplicates": duplicate_count
        },
        "results": results,
        "verification_note": (
            "Format validation only. Entity existence has not "
            "been verified against MCA records."
        )
    })


# Handle oversized requests
@app.errorhandler(413)
def request_too_large(error):
    return jsonify({
        "success": False,
        "message": "Request is too large. Reduce the input size."
    }), 413


if __name__ == "__main__":
    app.run(debug=True)
if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )