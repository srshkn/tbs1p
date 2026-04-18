from app.schemas.schemas import APIModel


class User(APIModel):
    id: str
    email: str
    role: str
    createdAt: str


class Token(APIModel):
    token: str


class DummyLoginRequest(APIModel):
    role: str
