import random
import requests
import json
from pathlib import Path
import datetime

# Base URLs
BASE_URL = "https://in-info-web20.luddy.indianapolis.iu.edu/apis/default/fhir"
TARGET_FHIR_URL = "http://137.184.71.65:8080/fhir/Patient"
CONDITION_URL = "http://137.184.71.65:8080/fhir/Condition"
BASE_HERMES_URL = "http://159.65.173.51:8080/v1/snomed"

# Directory to store files
data_dir = Path("data")
data_dir.mkdir(exist_ok=True)

# Load access token
def load_access_token():
    file_path = data_dir / "access_token.json"
    if not file_path.exists():
        print("Error: access_token.json file not found.")
        return None
    try:
        with open(file_path, 'r') as f:
            return json.load(f).get("access_token")
    except Exception as e:
        print(f"Token load error: {e}")
        return None

# Build headers
def build_auth_headers():
    token = load_access_token()
    return {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

# Fetch patient from OpenEMR
def fetch_patient_by_name(first_name, last_name, headers):
    url = f"{BASE_URL}/Patient?given={first_name}&family={last_name}&birthdate=lt2000-01-01"
    response = requests.get(url, headers=headers)
    print("Searching patient at:", response.url)

    if response.status_code != 200:
        print("Patient search failed:", response.status_code)
        return None

    data = response.json()
    if 'entry' in data and data['entry']:
        return data['entry'][0]['resource']
    else:
        print("No matching patient found.")
        return None

# Fetching original condition
def fetch_condition_for_patient(patient_resource_id, headers):
    url = f"{BASE_URL}/Condition?patient={patient_resource_id}"
    response = requests.get(url, headers=headers)

    if response.status_code != 200:
        print("Failed to fetch condition.")
        return None, None, None

    data = response.json()
    if 'entry' in data and data['entry']:
        condition = data['entry'][10]['resource']
        code = condition['code']['coding'][0].get('code')
        display = condition['code']['coding'][0].get('display', 'No display')
        print(f"Original Condition found: {display} (Code: {code})")

        # Save the original condition
        with open(data_dir / "task1_original_condition.json", "w") as f:
            json.dump(condition, f, indent=2)

        return condition, code, display
    else:
        print("No condition found for patient.")
        return None, None, None

# Retrieve parent SNOMED concept
def retrieve_parent_snomed_concept(snomed_code):
    url = f"{BASE_HERMES_URL}/search?constraint=>! {snomed_code}"
    response = requests.get(url)

    if response.status_code == 200:
        try:
            data = response.json()
            if data:
                parent = data[0]
                print(f"Parent Term: {parent['preferredTerm']} (ID: {parent['conceptId']})")
                return parent['conceptId'], parent['preferredTerm']
        except Exception as e:
            print("Failed to parse SNOMED response:", e)
    else:
        print("Hermes API error:", response.status_code)
    return None, None

# Format address
def format_patient_address(address):
    return (f"{', '.join(address.get('line', []))}, "
            f"{address.get('city', '')}, {address.get('district', '')}, "
            f"{address.get('state', '')} {address.get('postalCode', '')}").strip(", ")

# Create new patient
def create_patient_resource(patient_data, headers):
    random_patient_id = str(random.randint(10000, 99999))
    print(f"Creating new patient with ID: {random_patient_id}")

    payload = {
        "resourceType": "Patient",
        "meta": {
            "profile": [
                "http://example.org/StructureDefinition/my-patient-profile"
            ]
        },
        "text": {
            "status": "generated",
            "div": "<div xmlns=\"http://www.w3.org/1999/xhtml\">Patient summary narrative</div>"
        },
        "identifier": [{
            "use": "usual",
            "type": {
                "coding": [{
                    "system": "http://terminology.hl7.org/CodeSystem/v2-0203",
                    "code": "MR"
                }]
            },
            "system": "urn:oid:1.2.36.146.595.217.0.1",
            "value": random_patient_id
        }],
        "active": True,
        "name": [{
            "use": "official",
            "family": patient_data.get("name", [{}])[0].get("family", ""),
            "given": patient_data.get("name", [{}])[0].get("given", [])
        }],
        "gender": patient_data.get("gender", "unknown"),
        "birthDate": patient_data.get("birthDate", ""),
        "address": [{
            "line": addr.get("line", []),
            "city": addr.get("city", ""),
            "district": addr.get("district", "") or "Unknown",
            "state": addr.get("state", ""),
            "postalCode": addr.get("postalCode", ""),
            "text": format_patient_address(addr)
        } for addr in patient_data.get("address", [])],
        "deceasedBoolean": False
    }

    response = requests.post(TARGET_FHIR_URL, headers=headers, json=payload)
    if response.status_code == 201:
        patient_response = response.json()
        patient_id = patient_response.get('id')
        print(f"Patient created successfully. Resource ID: {patient_id}")

        try:
            # Save patient ID
            with open(data_dir / "task1_patient_id.txt", "w") as f:
                f.write(patient_id)

            # Save full patient resource
            with open(data_dir / "coding_task1_output.json", "w") as f:
                json.dump(patient_response, f, indent=2)

            print("Patient ID and resource saved.")
        except Exception as e:
            print(f"Failed to write to file: {e}")

        return patient_id
    else:
        print("Failed to create patient.")
        print(response.text)
        return None

# Creating condition using parent concept
def create_condition_using_parent(patient_id, parent_code, parent_term, original_condition, headers):
    today = datetime.date.today().isoformat()

    payload = {
        "resourceType": "Condition",
        "meta": {
            "profile": ["http://example.org/StructureDefinition/my-condition-profile"]
        },
        "text": {
            "status": "generated",
            "div": f"<div xmlns=\"http://www.w3.org/1999/xhtml\">Condition: {parent_term}</div>"
        },
        "subject": {"reference": f"Patient/{patient_id}"},
        "code": {
            "coding": [{
                "system": "http://snomed.info/sct",
                "code": str(parent_code),
                "display": parent_term
            }],
            "text": parent_term
        },
        "clinicalStatus": original_condition.get("clinicalStatus"),
        "verificationStatus": original_condition.get("verificationStatus"),
        "category": original_condition.get("category"),
        "severity": original_condition.get("severity"),
        "bodySite": original_condition.get("bodySite"),
        "onsetDateTime": today
    }

    response = requests.post(CONDITION_URL, headers=headers, json=payload)
    if response.status_code == 201:
        print(f"Parent concept condition posted. New ID: {response.json().get('id')}")
        with open(data_dir / "task1_parent_condition.json", "w") as f:
            json.dump(payload, f, indent=2)
    else:
        print("Failed to post parent condition.")
        print(response.text)

# MAIN EXECUTION
if __name__ == "__main__":
    headers = build_auth_headers()
    first_name = "Jayson"
    last_name = "Denesik"

    if headers:
        patient_data = fetch_patient_by_name(first_name, last_name, headers)
        if patient_data:
            condition_data, condition_code, condition_display = fetch_condition_for_patient(patient_data['id'], headers)
            if condition_data:
                parent_code, parent_term = retrieve_parent_snomed_concept(condition_code)
                if parent_code and parent_term:
                    new_patient_id = create_patient_resource(patient_data, headers)
                    if new_patient_id:
                        create_condition_using_parent(new_patient_id, parent_code, parent_term, condition_data, headers)