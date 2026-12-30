
from flask import Flask, render_template, request, jsonify
import re
from datetime import datetime

app = Flask(__name__)

STATE_CODES = {
    "AN": "Andaman and Nicobar Islands",
    "AP": "Andhra Pradesh",
    "AR": "Arunachal Pradesh",
    "AS": "Assam",
    "BR": "Bihar",
    "CH": "Chandigarh",
    "CG": "Chhattisgarh",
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

COMPANY_TYPES = {
    "PLC": "Public Limited Company",
    "PTC": "Private Limited Company",
    "OPC": "One Person Company"
}


def validate_identifier(identifier):
    identifier = identifier.strip().upper()

    cin_pattern = r"^[LU][0-9]{5}[A-Z]{2}[0-9]{4}[A-Z]{3}[0-9]{6}$"
    llpin_pattern = r"^[A-Z]{3}-[0-9]{4}$"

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

        current_year = datetime.now().year

        if year < 1857 or year > current_year:
            warnings.append("Incorporation year is outside the expected range.")

        return {
            "identifier": identifier,
            "type": "CIN",
            "valid": True,
            "status": "Valid format",
            "warnings": warnings,
            "details": {
                "listing_status": (
                    "Listed" if identifier[0] == "L" else "Unlisted"
                ),
                "industry_code": identifier[1:6],
                "state_code": state_code,
                "state": state or "Unknown state code",
                "incorporation_year": str(year),
                "company_type_code": company_code,
                "company_type": company_type or "Unknown company type",
                "registration_number": identifier[15:21]
            }
        }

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

    return {
        "identifier": identifier,
        "type": "Unknown",
        "valid": False,
        "status": "Invalid format",
        "warnings": [],
        "details": {
            "message": "Identifier does not match the recognised CIN or LLPIN format."
        }
    }


@app.route("/")
def home():
    return render_template("index.html")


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

    if any(not isinstance(item, str) for item in identifiers):
        return jsonify({
            "success": False,
            "message": "Every identifier must be text."
        }), 400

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

        results.append(result)

    valid_count = sum(1 for item in results if item["valid"])
    invalid_count = len(results) - valid_count

    return jsonify({
        "success": True,
        "summary": {
            "total": len(results),
            "valid": valid_count,
            "invalid": invalid_count,
            "duplicates": sum(
                1 for item in results if item["duplicate"]
            )
        },
        "results": results,
        "verification_note": (
            "Format validation only. Entity existence has not "
            "been verified against MCA records."
        )
    })
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "message": "Invalid request data."
        }), 400

    identifiers = data.get("identifiers")

    if not isinstance(identifiers, list):
        return jsonify({
            "success": False,
            "message": "Identifiers must be provided as a list."
        }), 400

    if not identifiers:
        return jsonify({
            "success": False,
            "message": "Please enter at least one identifier."
        }), 400

    if len(identifiers) > 500:
        return jsonify({
            "success": False,
            "message": "Maximum 500 identifiers allowed per request."
        }), 400

    results = []
    seen = set()

    for item in identifiers:

        if not isinstance(item, str):
            continue

        identifier = item.strip().upper()

        if not identifier:
            continue

        result = validate_identifier(identifier)
        result["duplicate"] = identifier in seen
        seen.add(identifier)

        results.append(result)

    valid_count = sum(1 for item in results if item["valid"])
    invalid_count = len(results) - valid_count

    return jsonify({
        "success": True,
        "summary": {
            "total": len(results),
            "valid": valid_count,
            "invalid": invalid_count,
            "duplicates": sum(
                1 for item in results if item["duplicate"]
            )
        },
        "results": results,
        "verification_note": (
            "Format validation only. Entity existence has not "
            "been verified against MCA records."
        )
    })


if __name__ == "__main__":
    app.run(debug=True)
