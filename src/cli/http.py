"""Minnow CLI HTTP"""
import os
import httpx

def base_url() -> str:
    """Base URL"""
    return os.environ.get("MINNOW_CONTROLLER_URL", "http://127.0.0.1:8001")

def client() -> httpx.Client:
    """Client"""
    return httpx.Client(base_url=base_url(), timeout=10.0)
