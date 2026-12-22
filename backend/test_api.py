import main
from fastapi.testclient import TestClient

client = TestClient(main.app)

def test_endpoints():
    r1 = client.get("/api/health")
    print("/api/health:", r1.status_code, r1.json())
    
    r2 = client.get("/api/geo")
    print("/api/geo:", r2.status_code, r2.json())
    
    r3 = client.post("/api/user/language", json={"telegram_id": "test_user", "language": "si"})
    print("/api/user/language:", r3.status_code, r3.json())
    
    r4 = client.get("/api/daily-quiz?telegram_id=test_user")
    print("/api/daily-quiz:", r4.status_code, r4.json())

if __name__ == "__main__":
    test_endpoints()
