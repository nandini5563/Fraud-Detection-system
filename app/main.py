from fastapi import FastAPI
from pydantic import BaseModel
from app.utils import analyze_input

from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class InputData(BaseModel):
    type: str
    data: str

@app.get("/")
def home():
    return {"message": "EMAFIS 2.0 API Running 🚀"}

@app.post("/analyze")
def analyze(data: InputData):
    result = analyze_input(data.type, data.data)
    return result
