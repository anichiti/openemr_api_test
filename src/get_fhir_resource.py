import requests
access_token = ''
url = 'https://in-info-web20.luddy.indianapolis.iu.edu/apis/default/fhir/Patient'
headers = {
    "Authorization": f"Bearer {access_token}"
}

response = requests.get(url=url, headers=headers)
print(response.json())
