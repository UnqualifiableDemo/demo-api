"""Contrôle HTTP local dans un processus isolé avec port attribué par macOS."""

import socket
import subprocess
import sys
import time

import httpx


def main():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        fd = sock.fileno()
        server = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app.main:app", "--fd", str(fd)],
            pass_fds=(fd,),
        )
        try:
            with httpx.Client(base_url=f"http://127.0.0.1:{port}", trust_env=False) as api:
                for _ in range(100):
                    if server.poll() is not None:
                        raise RuntimeError("Échec du lancement Uvicorn")
                    try:
                        assert api.get("/health").json() == {"status": "ok"}
                        break
                    except httpx.ConnectError:
                        time.sleep(0.05)
                else:
                    raise TimeoutError("API indisponible")
                url = "/api/v1/clients"
                assert api.get(url).json() == []
                data = dict(civility="female", lastname="Martin", firstname="Ada",
                            email="ada@example.org", customerType="individual",
                            emailNotifications=True, smsNotifications=False)
                response = api.post(url, json=data)
                assert response.status_code == 201
                path = response.headers["location"]
                assert api.get(path).json() == response.json()
                assert api.patch(path, json={"phone": "0123"}).json()["phone"] == "0123"
                assert api.put(path, json=data).json()["phone"] is None
                assert api.delete(path).status_code == 204
                assert api.get(url).json() == []
        finally:
            server.terminate()
            server.wait(timeout=10)


if __name__ == "__main__":
    main()
