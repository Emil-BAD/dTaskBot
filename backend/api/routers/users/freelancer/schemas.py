from pydantic import BaseModel, ConfigDict


class UpdateFreelancerBioSchema(BaseModel):
    """
    Форма для описания
    """
    new_bio: str


class FreelancerSchema(BaseModel):
    """
    Схема с краткой информацией фрилансера. Скоро перенесем на отдельный апи по фрилансерам мб
    \f
    Attributes:
        id (int): айди фрилансера
        username (str): имя пользователя
        full_name (str): полное имя
        bio (str): описание о себе
        phone (str): номер телефона
    """
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str | None
    full_name: str
    bio: str | None
    phone: str | None
