"""MedAI automated tests (run from backend/). External services (Groq, Pinecone) are mocked."""
import sys, json
sys.path.insert(0, ".")
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
import main
client = TestClient(main.app)

def test_TC01_health():
    r = client.get("/health"); assert r.status_code == 200 and r.json() == {"status": "healthy"}

def test_TC02_root():
    r = client.get("/"); assert r.status_code == 200 and r.json()["status"] == "ok"

def test_TC03_empty_chat_message():
    r = client.post("/api/chat/message", json={"message": "   "}); assert r.status_code == 400

def test_TC04_upload_unsupported_type():
    r = client.post("/api/chat/upload", files={"file": ("virus.exe", b"x")}); assert r.status_code == 415

def test_TC05_triage_missing_fields():
    r = client.post("/api/triage/assess", data={"symptoms": "fever"}); assert r.status_code == 422

def test_TC06_allergen_filter():
    from services.diet_service import filter_allergens
    out = filter_allergens(["Peanut butter toast", "Oats with banana"], ["peanut"])
    assert out == ["Oats with banana"]

def test_TC07_chunker():
    from utils.chunker import split_text_into_chunks
    ch = split_text_into_chunks("word " * 600, chunk_size=500, chunk_overlap=50)
    assert len(ch) > 1 and all(len(c) <= 500 for c in ch)

def test_TC08_txt_parser():
    from utils.document_parser import parse_uploaded_file
    assert parse_uploaded_file("n.txt", b"hello") == ("hello", "txt")
    try: parse_uploaded_file("n.exe", b"x"); assert False
    except ValueError: pass

def test_TC09_chat_end_to_end_mocked_llm():
    with patch("services.rag_service.generate_response", return_value="Paracetamol is an analgesic."):
        r = client.post("/api/chat/message", json={"message": "What is paracetamol?"})
    assert r.status_code == 200 and "Paracetamol" in r.json()["answer"] and r.json()["used_rag"] is False

def test_TC10_triage_end_to_end_mocked_llm():
    fake = {"risk_level": "emergency", "summary": "s", "actions": [], "extra_guidance": []}
    with patch("routes.triage.assess_triage", return_value={**fake, "risk_level": "EMERGENCY"}):
        r = client.post("/api/triage/assess", data={"symptoms": "chest pain and sweating", "age": "55", "gender": "male"})
    assert r.status_code == 200 and r.json()["risk_level"] == "EMERGENCY"

def test_TC11_triage_uppercases_risk_level():
    import services.triage_service as t
    mock = MagicMock(); mock.chat.completions.create.return_value.choices = [MagicMock(message=MagicMock(content=json.dumps({"risk_level": "urgent"})))]
    with patch("groq.Groq", return_value=mock):
        assert t.assess_triage("cough", "2d", "30", "f", "")["risk_level"] == "URGENT"
