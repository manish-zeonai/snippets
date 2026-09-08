import base64, json

token = ""

def decode_jwt_part(part):
    padded = part + "=" * (-len(part) % 4)  # fix padding
    return json.loads(base64.urlsafe_b64decode(padded))

header, payload, signature = token.split(".")

print(decode_jwt_part(header))   # {'alg': 'HS256', 'typ': 'JWT'}
print(decode_jwt_part(payload))  # dict with userId, OrgID, userType, etc.
