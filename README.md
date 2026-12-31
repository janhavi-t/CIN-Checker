
# CIN Checker
Live Demo: https://cin-checker-4vvd.onrender.com/

A web-based tool for validating Indian Company Identification Numbers (CIN) and Limited Liability Partnership Identification Numbers (LLPIN).

## Features

- Validate multiple CINs and LLPINs in one batch.
- Identify CIN and LLPIN formats.
- Extract available CIN details, including listing status, industry code, state, incorporation year and company type.
- Detect duplicate identifiers.
- Display validation summaries.
- Search and filter validation results.
- Export results as a CSV file.
- Display warnings for unrecognised CIN codes and unusual incorporation years.
- CIN and LLPIN format validation
- Company and LLP registry lookup through FileSure API
- API failure handling with independent format validation
- Sample identifiers for quick testing
- Duplicate detection
- Search and filter validation results
- CSV export

## Technology Stack

- **Backend:** Python, Flask
- **Frontend:** HTML, CSS, JavaScript
- **Testing:** Python unittest

## Project Structure

```text
CIN-Checker/
├── app.py
├── requirements.txt
├── .gitignore
├── templates/
│   └── index.html
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── script.js
└── tests/
    └── test_validation.py
```

## Installation and Setup

1. Clone the repository:

   `git clone <repository-url>`

2. Navigate to the project folder:

   `cd CIN-Checker`

3. Create a virtual environment:

   `python -m venv .venv`

4. Activate the virtual environment:

   Windows PowerShell:
   `.\.venv\Scripts\Activate.ps1`

5. Install dependencies:

   `pip install -r requirements.txt`

6. Start the application:

   `python app.py`

7. Open the application in your browser:

   `http://127.0.0.1:5000/`

## Running Tests

Run the automated tests using:

`python -m unittest discover -s tests -v`

## Important Limitation

This application currently performs structural format validation. It does not verify whether a company or LLP actually exists or is active in the Ministry of Corporate Affairs (MCA) registry.

A correctly formatted identifier should not be treated as proof of official registration.

- Registry verification depends on FileSure API availability and sandbox/live access.
- Format validation works independently of registry verification.
- Sandbox access is limited to supported sample records.

## Future Improvements

- Integrate an authoritative company and LLP registry data source.
- Improve identifier validation using verified reference codes.
- Expand automated test coverage.
