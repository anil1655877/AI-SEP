import asyncio
from httpx import AsyncClient
import pyotp

async def main():
    async with AsyncClient(base_url='http://test') as client:
        reg = {
            "email": "debug_mfa2@acme.com",
            "password": "SecurePassword123!",
            "first_name": "Debug",
            "last_name": "User",
            "organization_name": "Debug Org",
            "domain": "acme.com"
        }
        await client.post('/api/v1/auth/register', json=reg)
        login_payload = {"email": reg["email"], "password": reg["password"]}
        res_login = await client.post('/api/v1/auth/login', json=login_payload)
        token = res_login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        # enroll
        enroll_res = await client.post('/api/v1/mfa/enroll', headers=headers)
        secret = enroll_res.json()["totp_secret"]
        totp = pyotp.totp.TOTP(secret)
        code = totp.now()
        verify_res = await client.post('/api/v1/mfa/enroll/verify', json={"code": code}, headers=headers)
        backup_codes = verify_res.json()["backup_codes"]
        # second login to get challenge token
        res_login2 = await client.post('/api/v1/auth/login', json=login_payload)
        data2 = res_login2.json()
        print('login2 data', data2)
        challenge_token = data2.get('challenge_token')
        # login mfa with backup code
        mfa_res = await client.post('/api/v1/auth/login/mfa', json={"challenge_token": challenge_token, "code": backup_codes[0]})
        print('MFA response status', mfa_res.status_code)
        print('MFA response json', mfa_res.json())

if __name__ == '__main__':
    asyncio.run(main())
