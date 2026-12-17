from fastapi import APIRouter

from . import face, favorites, library, mood, playlists, recommend, songs, system

api_router = APIRouter(prefix="/api")
api_router.include_router(system.router, tags=["system"])
api_router.include_router(songs.router, tags=["songs"])
api_router.include_router(mood.router, tags=["mood"])
api_router.include_router(recommend.router, tags=["recommend"])
api_router.include_router(face.router, tags=["face"])
api_router.include_router(library.router, tags=["library"])
api_router.include_router(playlists.router, tags=["playlists"])
api_router.include_router(favorites.router, tags=["favorites"])

__all__ = ["api_router"]
