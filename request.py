from datetime import datetime, timedelta
import jwt
import requests
import os

JWT_TOKEN_SECRET = os.environ["JWT_TOKEN_SECRET"]
API_URL_PREFIX = os.getenv("API_URL_PREFIX", "https://www.invoiceai-api.zeonai.com/iafdms-node-api/")


def get_fresh_token(secret: str = None):
    """
    :return:
    """
    now = datetime.now()
    now_plus_5 = now + timedelta(minutes=5)
    unix_timestamp_now = int(now.timestamp())
    unix_timestamp_now_plus_5 = int(now_plus_5.timestamp())
    encoded_jwt = jwt.encode({"iss": "deepdelve@iaf", "aud": "www.zeonai.com", "iat": unix_timestamp_now,
                              "exp": unix_timestamp_now_plus_5}, secret, algorithm="HS256")

    return encoded_jwt

def get_meta(user_id:str, org_id:str, token, api_url_prefix):
    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {token}'
    }

    try:
        response = requests.get(api_url_prefix+f"resources/get/{org_id}/{user_id}", headers=headers)
        print(response)
        response = response.json()
        if response.get('code') == '200':
            data = response.get("data")
            doc_ids = data["files"]
            print("Success:", response.get('data'))
            return doc_ids
        else:
            print(response)
            print("Error occured:", response.get('message'))
            return []

    except requests.exceptions.RequestException as e:
        print(f"Error making request: {e}")
        return []

def get_user_access(user_id:str, org_id:str):
    access_ids = []
    try:
        token = get_fresh_token(JWT_TOKEN_SECRET)
        # print(token)
        access_ids = get_meta(user_id = user_id, org_id = org_id, token= token, api_url_prefix=API_URL_PREFIX)
    except Exception as e:
        print("exception occured for doc id ", e)
    return access_ids

access = get_user_access(org_id= "Deeprobe", user_id="6dad9d68-ca47-4609-b14a-c64ad46db034")
