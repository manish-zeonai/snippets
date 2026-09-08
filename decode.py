import base64, json

token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VySWQiOiI2MDA0NDUyMi1hMzQwLTRkNDUtOThjMS1lOWVhOWU3NTE0M2EiLCJPcmdJRCI6MTAsInVzZXJUeXBlIjoic3VwZXJfYWRtaW4iLCJpYXQiOjE3ODUxNDc4NzcsImV4cCI6MTc4NTE5MTA3N30.yYMk5Q4Ft_h8EwGRN76J7SbiUOthSAKPITbZIpuG108"

def decode_jwt_part(part):
    padded = part + "=" * (-len(part) % 4)  # fix padding
    return json.loads(base64.urlsafe_b64decode(padded))

header, payload, signature = token.split(".")

print(decode_jwt_part(header))   # {'alg': 'HS256', 'typ': 'JWT'}
print(decode_jwt_part(payload))  # dict with userId, OrgID, userType, etc.