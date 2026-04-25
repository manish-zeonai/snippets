import paramiko
import getpass

host = "s-ca6078f3a355480aa.server.transfer.ap-southeast-2.amazonaws.com"
username = "postcourier_user"
key_path = "./../postcourier_user"

# Prompt securely for the passphrase
passphrase = getpass.getpass("Enter private key passphrase: ")

private_key = paramiko.RSAKey.from_private_key_file(key_path, password=passphrase)

transport = paramiko.Transport((host, 22))
transport.connect(username=username, pkey=private_key)
sftp = paramiko.SFTPClient.from_transport(transport)

base_dir = "org/PC-2020-2029"
years = range(2020, 2030)
months = [
    "01", "02", "03", "04", "05", "06",
    "07", "08", "09", "10", "11", "12"
]

for year in years:
    year_path = f"{base_dir}/{year}"
    try:
        sftp.mkdir(year_path)
        print(f"Created: {year_path}")
    except IOError:
        print(f"Exists or no permission: {year_path}")

    for month in months:
        month_path = f"{year_path}/{month}"
        try:
            sftp.mkdir(month_path)
            print(f"  Created: {month_path}")
        except IOError:
            print(f"  Exists or no permission: {month_path}")

sftp.close()
transport.close()
print("\n Folder structure creation complete.")
