"""FastAPI dependency injection providers.

Replaces module-level singletons with proper dependency injection
so services can be tested and swapped more easily.
"""

from fastapi import Depends
from typing import Optional
from app.core.enums import TradingMode
from app.config import settings


# Lazy-init singletons with dependency injection
class ServiceContainer:
    """Container for all services — initialized on first use, shared thereafter."""

    def __init__(self):
        self._data_store = None
        self._signal_service = None
        self._dashboard_service = None
        self._report_service = None
        self._predictor = None
        self._model_registry = None
        self._order_manager = None
        self._retrain_service = None

    @property
    def data_store(self):
        if self._data_store is None:
            from app.data.storage import DataStore
            self._data_store = DataStore()
        return self._data_store

    @property
    def signal_service(self):
        if self._signal_service is None:
            from app.services.signal_service import SignalService
            self._signal_service = SignalService()
        return self._signal_service

    @property
    def dashboard_service(self):
        if self._dashboard_service is None:
            from app.services.dashboard_service import DashboardService
            self._dashboard_service = DashboardService()
        return self._dashboard_service

    @property
    def report_service(self):
        if self._report_service is None:
            from app.services.report_service import ReportService
            self._report_service = ReportService()
        return self._report_service

    @property
    def predictor(self):
        if self._predictor is None:
            from app.models.predict import Predictor
            self._predictor = Predictor()
        return self._predictor

    @property
    def model_registry(self):
        if self._model_registry is None:
            from app.models.registry import ModelRegistryClient
            self._model_registry = ModelRegistryClient()
        return self._model_registry

    @property
    def order_manager(self):
        if self._order_manager is None:
            from app.execution.order_manager import OrderManager
            self._order_manager = OrderManager(
                mode=TradingMode.LIVE if settings.live_mode else TradingMode.PAPER
            )
        return self._order_manager

    @property
    def retrain_service(self):
        if self._retrain_service is None:
            from app.services.retrain_service import RetrainService
            self._retrain_service = RetrainService()
        return self._retrain_service


# Global container instance
container = ServiceContainer()


# FastAPI dependency functions
def get_data_store():
    return container.data_store


def get_signal_service():
    return container.signal_service


def get_dashboard_service():
    return container.dashboard_service


def get_report_service():
    return container.report_service


def get_predictor():
    return container.predictor


def get_model_registry():
    return container.model_registry


def get_order_manager():
    return container.order_manager


def get_retrain_service():
    return container.retrain_service
