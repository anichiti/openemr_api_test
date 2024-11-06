import requests
from pprint import pprint
from pathlib import Path
from src.registration import data_dir


def get_access_token_from_file():
    file_path = Path(data_dir / "access_token.txt")
    with open(file_path, 'r') as f:
        access_token_string = f.readline().strip()
        access_token = access_token_string.split(':')[1]
    return access_token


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
    get_fhir_resource(resource_name='Condition')
    # get_fhir_patient(resource_id='985ac6ec-8b98-437c-87c7-d90d9c262779')
