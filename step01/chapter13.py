from typing import Literal
from pydantic import BaseModel, ValidationError
from pydantic import Field


class Message(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str


msg = Message(role="user", content="연차는 며칠이야?")
print(msg)
print(msg.role)
print(msg.model_dump())
print(msg.model_dump_json())

try:
    Message(role="admin", content=123)
except ValidationError as e:
    print(e)


class Settings(BaseModel):
    model: str = "gpt-6-luna"
    max_tokens: int = Field(500, ge=1, le=4000)
    temperature: float = Field(0.7, ge=0, le=2)
    stream: bool = False


s = Settings(max_tokens="1000", temperature="3", stream="true")
print(s)
print(type(s.max_tokens))

try:
    Settings(max_tokens="많이")
except ValidationError as e:
    print(e)

from pydantic import Field

class Message(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str = Field(min_length=1, max_length=2000)

from pydantic import field_validator

class Message(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str = Field(min_length=1, max_length=2000)

    @field_validator("content")
    @classmethod
    def strip_content(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("내용이 비어 있다")
        return value