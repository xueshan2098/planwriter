from pydantic import BaseModel, Field

class UserCreate(BaseModel):
    username: str = Field(min_length=2, max_length=50)
    password: str = Field(min_length=6, max_length=100)
    display_name: str = ""

class UserRead(BaseModel):
    id: int
    username: str
    display_name: str
    role: str
    is_approved: bool = False
    class Config:
        from_attributes = True
