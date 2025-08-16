# api/schemas/client.py
from typing import Optional, List, Any
from pydantic import BaseModel, Field


class ClientOut(BaseModel):
    """
    Schéma de sortie pour un client (GET).
    Les champs sont optionnels parce que dans tes données beaucoup peuvent être null.
    """
    id: str = Field(..., description="ID MongoDB converti en string")
    SK_ID_CURR: Optional[int] = None
    AMT_INCOME_TOTAL: Optional[float] = None
    AMT_CREDIT: Optional[float] = None
    TARGET: Optional[int] = None

    NAME_CONTRACT_TYPE: Optional[str] = None
    CODE_GENDER: Optional[str] = None
    FLAG_OWN_CAR: Optional[str] = None
    FLAG_OWN_REALTY: Optional[str] = None

    CNT_CHILDREN: Optional[int] = None
    AMT_ANNUITY: Optional[float] = None
    AMT_GOODS_PRICE: Optional[float] = None

    NAME_INCOME_TYPE: Optional[str] = None
    NAME_EDUCATION_TYPE: Optional[str] = None
    NAME_FAMILY_STATUS: Optional[str] = None
    NAME_HOUSING_TYPE: Optional[str] = None

    REGION_POPULATION_RELATIVE: Optional[float] = None
    DAYS_BIRTH: Optional[int] = None
    DAYS_EMPLOYED: Optional[int] = None
    OWN_CAR_AGE: Optional[int] = None

    FLAG_MOBIL: Optional[int] = None
    FLAG_EMP_PHONE: Optional[int] = None
    FLAG_CONT_MOBILE: Optional[int] = None
    FLAG_EMAIL: Optional[int] = None

    OCCUPATION_TYPE: Optional[str] = None
    CNT_FAM_MEMBERS: Optional[int] = None
    REGION_RATING_CLIENT: Optional[int] = None
    REGION_RATING_CLIENT_W_CITY: Optional[int] = None

    EXT_SOURCE_1: Optional[float] = None
    EXT_SOURCE_2: Optional[float] = None
    EXT_SOURCE_3: Optional[float] = None

    HOUSETYPE_MODE: Optional[str] = None
    TOTALAREA_MODE: Optional[float] = None

    DEF_30_CNT_SOCIAL_CIRCLE: Optional[int] = None
    DEF_60_CNT_SOCIAL_CIRCLE: Optional[int] = None

    DAYS_LAST_PHONE_CHANGE: Optional[int] = None

    AMT_REQ_CREDIT_BUREAU_HOUR: Optional[int] = None
    AMT_REQ_CREDIT_BUREAU_DAY: Optional[int] = None
    AMT_REQ_CREDIT_BUREAU_WEEK: Optional[int] = None
    AMT_REQ_CREDIT_BUREAU_MON: Optional[int] = None
    AMT_REQ_CREDIT_BUREAU_QRT: Optional[int] = None
    AMT_REQ_CREDIT_BUREAU_YEAR: Optional[int] = None

    FLAG_DOCUMENT_COUNT: Optional[int] = None

    # Si tu veux accéder à d'autres champs non listés, ils seront acceptés grâce à extra = "allow"
    class Config:
        orm_mode = True
        extra = "allow"
        schema_extra = {
            "example": {
                "id": "67dabf1bc66927499bff39d7",
                "SK_ID_CURR": 100002,
                "AMT_INCOME_TOTAL": 202500.0,
                "AMT_CREDIT": 406597.5,
                "TARGET": 1,
                "NAME_CONTRACT_TYPE": "Cash loans",
                "CODE_GENDER": "M",
                "FLAG_OWN_CAR": "N",
                "FLAG_OWN_REALTY": "Y",
                "CNT_CHILDREN": 0,
                "AMT_ANNUITY": 24700.5,
                "AMT_GOODS_PRICE": 351000.0,
                "NAME_INCOME_TYPE": "Working",
                "NAME_EDUCATION_TYPE": "Secondary / secondary special",
                "NAME_FAMILY_STATUS": "Single / not married",
                "NAME_HOUSING_TYPE": "House / apartment",
                "REGION_POPULATION_RELATIVE": 0.018801,
                "DAYS_BIRTH": -9461,
                "DAYS_EMPLOYED": -637,
                "OWN_CAR_AGE": None,
                "FLAG_MOBIL": 1,
                "FLAG_EMP_PHONE": 1,
                "FLAG_CONT_MOBILE": 1,
                "FLAG_EMAIL": 0,
                "OCCUPATION_TYPE": "Laborers",
                "CNT_FAM_MEMBERS": 1,
                "REGION_RATING_CLIENT": 2,
                "REGION_RATING_CLIENT_W_CITY": 2,
                "EXT_SOURCE_1": 0.0830369673913225,
                "EXT_SOURCE_2": 0.262948592747178,
                "EXT_SOURCE_3": 0.13937578009979,
                "HOUSETYPE_MODE": "block of flats",
                "TOTALAREA_MODE": 0.0149,
                "DEF_30_CNT_SOCIAL_CIRCLE": 2,
                "DEF_60_CNT_SOCIAL_CIRCLE": 2,
                "DAYS_LAST_PHONE_CHANGE": -1134,
                "AMT_REQ_CREDIT_BUREAU_HOUR": 0,
                "AMT_REQ_CREDIT_BUREAU_DAY": 0,
                "AMT_REQ_CREDIT_BUREAU_WEEK": 0,
                "AMT_REQ_CREDIT_BUREAU_MON": 0,
                "AMT_REQ_CREDIT_BUREAU_QRT": 0,
                "AMT_REQ_CREDIT_BUREAU_YEAR": 1,
                "FLAG_DOCUMENT_COUNT": 1,
            }
        }


class ClientsPage(BaseModel):
    total_count: int = Field(..., description="Nombre total de documents dans la collection (approx ou exact)")
    items: List[ClientOut] = Field(..., description="Liste des clients retournés selon skip/limit")
    skip: int = Field(0, ge=0)
    limit: int = Field(50, ge=1)

    class Config:
        schema_extra = {
            "example": {
                "total_count": 300000,
                "items": [ClientOut.Config.schema_extra["example"]],
                "skip": 0,
                "limit": 50,
            }
        }
