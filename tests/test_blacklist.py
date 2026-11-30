import json

import pytest
from pydantic import ValidationError

from src.manager import Manager
from src.models import BlacklistEntry, Parameters


def _write_blacklist(tmp_path, entries) -> str:
    """Pomocniczo: zapisuje czarną listę do tymczasowego pliku JSON i zwraca ścieżkę."""
    path = tmp_path / "blacklist.json"
    path.write_text(json.dumps(entries, ensure_ascii=False), encoding="utf-8")
    return str(path)


def test_blacklist_entry_model():
    entry = BlacklistEntry(name="Piotr Zły", reason="Zaległości w czynszu")
    assert entry.name == "Piotr Zły"
    assert entry.reason == "Zaległości w czynszu"

    with pytest.raises(ValidationError):
        BlacklistEntry(name="Bez Powodu")  # powód jest obowiązkowy


def test_default_blacklist_file_is_loaded():
    manager = Manager(Parameters())
    assert Parameters().blacklist_json_path == "data/blacklist.json"
    assert isinstance(manager.blacklist, list)
    assert len(manager.blacklist) >= 1
    for entry in manager.blacklist:
        assert isinstance(entry, BlacklistEntry)


def test_is_blacklisted(tmp_path):
    path = _write_blacklist(tmp_path, [
        {"name": "Piotr Zły", "reason": "Zaległości w czynszu"},
        {"name": "Anna Głośna", "reason": "Zakłócanie ciszy nocnej"},
    ])
    manager = Manager(Parameters(blacklist_json_path=path))

    assert len(manager.blacklist) == 2
    assert manager.is_blacklisted("Piotr Zły") is True
    assert manager.is_blacklisted("Anna Głośna") is True
    assert manager.is_blacklisted("Jan Nowak") is False
    # porównanie ignoruje wielkość liter i spacje na początku/końcu
    assert manager.is_blacklisted("  piotr zły ") is True


def test_get_blacklist_reason(tmp_path):
    path = _write_blacklist(tmp_path, [{"name": "Piotr Zły", "reason": "Zaległości w czynszu"}])
    manager = Manager(Parameters(blacklist_json_path=path))

    assert manager.get_blacklist_reason("Piotr Zły") == "Zaległości w czynszu"
    assert manager.get_blacklist_reason("PIOTR ZŁY") == "Zaległości w czynszu"
    assert manager.get_blacklist_reason("Jan Nowak") is None


def test_current_tenants_on_blacklist(tmp_path):
    path = _write_blacklist(tmp_path, [{"name": "Adam Kowalski", "reason": "Zniszczenie mienia"}])
    manager = Manager(Parameters(blacklist_json_path=path))

    # zwraca KLUCZE najemców (jak w tenants.json), którzy są na czarnej liście
    assert manager.find_blacklisted_tenants() == ["tenant-2"]


def test_missing_blacklist_file_means_empty_list(tmp_path):
    manager = Manager(Parameters(blacklist_json_path=str(tmp_path / "nie_istnieje.json")))
    assert manager.blacklist == []
    assert manager.is_blacklisted("Piotr Zły") is False