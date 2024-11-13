from pprint import pprint
import requests

BASE_HERMES_URL = 'http://159.65.173.51:8080/v1/snomed/concepts'


def get_basic_info(concept_id):
    """
    Fetches extended information for a given SNOMED CT concept ID.

    Parameters:
        concept_id (str): The SNOMED CT concept ID to retrieve information for.

    Returns:
        dict: The extended information of the concept, or an error message if the request fails.
    """
    try:
        # Construct the full URL
        url = f'{BASE_HERMES_URL}/{concept_id}'

        # Make the GET request
        response = requests.get(url)
        print(response.url)

        # Check if the response is successful
        if response.status_code == 200:
            return response.json()
        else:
            return {
                "error": f"Failed to fetch data. HTTP Status Code: {response.status_code}",
                "details": response.text
            }
    except requests.RequestException as e:
        # Handle network-related errors
        return {"error": "Network error occurred", "details": str(e)}


def get_concept_descriptions(concept_id):
    response = requests.get(f'{BASE_HERMES_URL}/{concept_id}/descriptions')
    print(response.url)
    data = response.json()
    pprint(data)


def get_extended(concept_id):
    response = requests.get(f'{BASE_HERMES_URL}/{concept_id}/extended')
    print(response.url)
    data = response.json()
    pprint(data)


# Example usage:
if __name__ == "__main__":
    snomed_concept_id = "80967001"  # Replace with a valid concept ID
    # pprint(get_basic_info(concept_id=snomed_concept_id))
    # get_concept_descriptions(concept_id=snomed_concept_id)
    get_extended(concept_id=snomed_concept_id)
