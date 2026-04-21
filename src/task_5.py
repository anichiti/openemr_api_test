import requests
import json
import datetime
from pathlib import Path
from hl7apy.core import Message
import random

# Base URLs
BASE_URL = "https://in-info-web20.luddy.indianapolis.iu.edu/apis/default/fhir"
ICD_MAPPING_URL = "https://clinicaltables.nlm.nih.gov/api/icd10cm/v3/search"

# Data directory
data_dir = Path("data")
data_dir.mkdir(exist_ok=True)

def load_access_token():
    file_path = data_dir / "access_token.json"
    if not file_path.exists():
        print("Error: access_token.json file not found.")
        return None
    try:
        with open(file_path, 'r') as json_file:
            return json.load(json_file).get("access_token")
    except Exception as e:
        print(f"Token read error: {e}")
        return None

def build_auth_headers():
    token = load_access_token()
    return {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

# Updated to use both given and family name
def fetch_patient_by_name(first_name, last_name, headers):
    url = f'{BASE_URL}/Patient?given={first_name}&family={last_name}&birthdate=lt2000-01-01'
    response = requests.get(url, headers=headers)
    print("Patient search URL:", response.url)
    if response.status_code != 200:
        print(f"Error fetching patient data: {response.status_code}")
        return None
    data = response.json()
    if 'entry' in data:
        for item in data['entry']:
            return item['resource']
    else:
        print('No patients found with that name.')
        return None

def fetch_condition_for_patient(patient_resource_id, headers):
    url = f'{BASE_URL}/Condition?patient={patient_resource_id}'
    response = requests.get(url=url, headers=headers)
    data = response.json()
    if 'entry' in data:
        condition = data['entry'][10]['resource']
        snomed_code = condition['code']['coding'][0]['code']
        condition_text = condition['code']['coding'][0].get('display', 'No display')
        print(f"Condition: {condition_text} (SNOMED ID: {snomed_code})")
        return snomed_code, condition_text
    return None, None

def map_snomed_to_icd(term):
    print(f"\n Searching ICD code for term: {term}")
    params = {
        "sf": "code,name",
        "df": "code,name",
        "terms": term,
        "maxList": 1
    }
    response = requests.get(ICD_MAPPING_URL, params=params)
    print("API URL:", response.url)
    print("Response Code:", response.status_code)
    try:
        data = response.json()
        print("API Response:", json.dumps(data, indent=2))
        if data[0] > 0:
            code_description_pair = data[3][0]
            icd_code = code_description_pair[0]
            icd_description = code_description_pair[1]
            return icd_code, icd_description
    except Exception as e:
        print("Error parsing ICD API response:", e)
    return None, None

def build_hl7_message(patient_data, condition_text, icd_code, icd_description):
    msg = Message("ADT_A01", version="2.5")

    # MSH Segment
    msg.msh.msh_1 = '|'
    msg.msh.msh_2 = '^~\\&'
    msg.msh.msh_3 = 'SendingApp'
    msg.msh.msh_4 = 'SendingFac'
    msg.msh.msh_5 = 'ReceivingApp'
    msg.msh.msh_6 = 'ReceivingFac'
    msg.msh.msh_7 = datetime.datetime.now().strftime('%Y%m%d%H%M%S')
    msg.msh.msh_9 = 'ADT^A01'
    msg.msh.msh_10 = str(random.randint(100000, 999999))
    msg.msh.msh_11 = 'P'
    msg.msh.msh_12 = '2.5'

    # PID Segment
    pid = msg.add_segment('PID')
    pid.pid_1 = '1'
    pid.pid_3 = patient_data.get('id', 'UNKNOWN')
    name = patient_data.get('name', [{}])[0]
    pid.pid_5 = f"{name.get('family', '')}^{name.get('given', [''])[0]}"
    birth_date = patient_data.get('birthDate', '').replace("-", "")
    pid.pid_7 = birth_date
    pid.pid_8 = patient_data.get('gender', '').upper()[0] if patient_data.get('gender') else ''

    # Address
    address = patient_data.get('address', [{}])[0]
    line = '^'.join(address.get('line', []))
    city = address.get('city', '')
    state = address.get('state', '')
    zip_code = address.get('postalCode', '')
    pid.pid_11 = f"{line}^{city}^{state}^{zip_code}"

    # PV1 Segment
    pv1 = msg.add_segment('PV1')
    pv1.pv1_1 = '1'
    pv1.pv1_2 = 'O'
    pv1.pv1_44 = datetime.datetime.now().strftime('%Y%m%d%H%M%S')

    # DG1 Segment
    dg1 = msg.add_segment('DG1')
    dg1.dg1_1 = '1'
    dg1.dg1_3 = f"{icd_code}^{icd_description}^ICD-10"
    dg1.dg1_4 = condition_text
    dg1.dg1_5 = 'A'

    return msg.to_er7()

def save_message_to_file(message_str, filename):
    with open(filename, 'w') as file:
        file.write(message_str)
    print(f"\n HL7 message saved to {filename}")

def main():
    headers = build_auth_headers()
    if not headers:
        print("Cannot proceed without access token.")
        return

    first_name = input("Enter patient's first name: ")
    last_name = input("Enter patient's last name: ")
    print(f"Searching patient: {first_name} {last_name}")
    patient_data = fetch_patient_by_name(first_name, last_name, headers)

    if not patient_data:
        print("No patient data found.")
        return
    print(f"Patient found: {patient_data.get('id')}")

    patient_id = patient_data.get('id')
    snomed_code, condition_text = fetch_condition_for_patient(patient_id, headers)

    if not snomed_code:
        print("No condition found.")
        return

    icd_code, icd_description = map_snomed_to_icd(condition_text)
    if not icd_code:
        print("ICD mapping failed. Using fallback.")
        icd_code, icd_description = "R69", "Unknown and unspecified causes of morbidity"
    else:
        print(f"Mapped to ICD: {icd_code} - {icd_description}")

    hl7_message = build_hl7_message(patient_data, condition_text, icd_code, icd_description)
    print("\n HL7 message generated:")
    print(hl7_message)

    save_message_to_file(hl7_message, "output_hl7_message.txt")

if __name__ == "__main__":
    main()

