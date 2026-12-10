import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from database import SupplierDirectory
from models import Category, Country, SupplierCreate, SupplierRateUpdate, SupplierStatusUpdate
from routes.suppliers import create_supplier, get_supplier, list_suppliers, update_supplier_rate, update_supplier_status


@pytest.fixture
def directory(tmp_path):
    with SupplierDirectory(tmp_path / "suppliers.json") as store:
        yield store


@pytest.fixture
def supplier(directory):
    return create_supplier(SupplierCreate(
        name="Synthetic packaging",
        country="USA",
        categories=["packaging_materials"],
        currency="USD",
        rate_per_shipment=10,
        status="active",
    ), directory)


def test_supplier_lifecycle_updates_rate_and_status(directory, supplier):
    update_supplier_rate(supplier.id, SupplierRateUpdate(rate_per_shipment=12.5), directory)
    update_supplier_status(supplier.id, SupplierStatusUpdate(status="suspended"), directory)
    saved = get_supplier(supplier.id, directory)
    assert saved.rate_per_shipment == 12.5
    assert saved.status == "suspended"


def test_supplier_filters_intersect_and_allow_empty_results(directory, supplier):
    results = list_suppliers(directory, Country.USA, Category.PACKAGING)
    assert [record.id for record in results] == [supplier.id]
    assert list_suppliers(directory, Country.SPAIN, Category.PACKAGING) == []


def test_invalid_rate_and_missing_supplier_leave_data_intact(directory, supplier):
    with pytest.raises(ValidationError):
        SupplierRateUpdate(rate_per_shipment=0)
    with pytest.raises(HTTPException) as error:
        update_supplier_rate(supplier.id + 1, SupplierRateUpdate(rate_per_shipment=20), directory)
    assert error.value.status_code == 404
    assert get_supplier(supplier.id, directory) == supplier
