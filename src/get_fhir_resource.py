import json
import requests
from pprint import pprint
from pathlib import Path
from src.registration import data_dir


def get_access_token_from_file():
    file_path = Path(data_dir / "access_token.json")
    if not file_path.exists():
        print("Error: access_token.json file not found.")
        return None
    try:
        with open(file_path, 'r') as json_file:
            json_data = json.load(json_file)
            access_token = json_data.get("access_token")
        return access_token
    except (json.JSONDecodeError, KeyError) as e:
        print(f"Error reading access token from file: {e}")
        return None


def get_fhir_resource(resource_name):
    access_token = get_access_token_from_file()
    url = f'https://in-info-web20.luddy.indianapolis.iu.edu/apis/default/fhir/{resource_name}'
    headers = {
        "Authorization": f"Bearer {access_token}"
    }
    response = requests.get(url=url, headers=headers)
    pprint(response.json())


def get_fhir_patient(resource_id):
    access_token = get_access_token_from_file()
    url = f'https://in-info-web20.luddy.indianapolis.iu.edu/apis/default/fhir/Patient/{resource_id}'
    headers = {
        "Authorization": f"Bearer {access_token}"
    }
    response = requests.get(url=url, headers=headers)
    pprint(response.json())


if __name__ == '__main__':
    print(get_access_token_from_file())
    # get_fhir_resource(resource_name='Patient')
    get_fhir_patient(resource_id='985ac6ec-8b98-437c-87c7-d90d9c262779')
