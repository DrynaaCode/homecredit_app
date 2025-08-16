# api/models/client.py
import logging
from typing import Any, Dict, List, Optional

from bson.objectid import ObjectId
from pymongo.collection import Collection
from pymongo.errors import PyMongoError

logger = logging.getLogger("homecredit.models.client")


class ClientModel:
    @staticmethod
    def _to_objectid(id_str: str) -> ObjectId:
        """
        Convertit un string en ObjectId — lève ValueError si invalide.
        (On garde ça si tu veux encore chercher par ObjectId).
        """
        try:
            return ObjectId(id_str)
        except Exception as e:
            raise ValueError(f"ID invalide: {id_str}") from e

    @staticmethod
    def list(collection: Collection, skip: int = 0, limit: int = 50, q: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Retourne une liste de documents (bruts) depuis Mongo.
        q : recherche regex insensible sur le champ 'name' (si présent) ou 'NAME_CONTRACT_TYPE'.
        """
        try:
            mongo_q = {}
            if q:
                # recherche simple : on cherche sur 'name' si présent sinon sur 'NAME_CONTRACT_TYPE'
                mongo_q = {
                    "$or": [
                        {"name": {"$regex": q, "$options": "i"}},
                        {"NAME_CONTRACT_TYPE": {"$regex": q, "$options": "i"}},
                    ]
                }
            cursor = collection.find(mongo_q).skip(skip).limit(limit)
            items = list(cursor)
            return items
        except PyMongoError as e:
            logger.exception("Erreur DB lors de list(): %s", e)
            raise

    @staticmethod
    def count(collection: Collection, q: Optional[str] = None) -> int:
        try:
            mongo_q = {}
            if q:
                mongo_q = {
                    "$or": [
                        {"name": {"$regex": q, "$options": "i"}},
                        {"NAME_CONTRACT_TYPE": {"$regex": q, "$options": "i"}},
                    ]
                }
            return collection.count_documents(mongo_q)
        except PyMongoError as e:
            logger.exception("Erreur DB lors de count(): %s", e)
            raise

    @staticmethod
    def get_by_id(collection: Collection, id_str: str) -> Optional[Dict[str, Any]]:
        """
        Cherche par ObjectId (si tu as des ObjectId en _id).
        """
        try:
            oid = ClientModel._to_objectid(id_str)
            return collection.find_one({"_id": oid})
        except ValueError:
            # id_str pas un ObjectId
            raise
        except PyMongoError as e:
            logger.exception("Erreur DB lors de get_by_id(%s): %s", id_str, e)
            raise

    @staticmethod
    def get_by_sk_id(collection: Collection, sk_id_curr: int) -> Optional[Dict[str, Any]]:
        """
        Cherche par SK_ID_CURR (entier). Retourne le document Mongo (ou None).
        """
        try:
            # s'assurer que sk_id_curr est un int
            if isinstance(sk_id_curr, str) and sk_id_curr.isdigit():
                sk_id_curr = int(sk_id_curr)
            return collection.find_one({"SK_ID_CURR": sk_id_curr})
        except PyMongoError as e:
            logger.exception("Erreur DB lors de get_by_sk_id(%s): %s", sk_id_curr, e)
            raise
