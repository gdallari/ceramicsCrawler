"""Tests for the orchestrator config loading and agent registry."""
import pytest
from pathlib import Path

from ceramics_crawler.agents.competitors import AGENT_REGISTRY
from ceramics_crawler.agents.orchestrator import load_competitor_configs


def test_agent_registry_has_all_competitors():
    expected = {
        "MarazziAgent",
        "EmilceramicaAgent",
        "RagnoAgent",
        "FlorimAgent",
        "AtlasConcordAgent",
        "IrisCeramicaAgent",
    }
    assert expected == set(AGENT_REGISTRY.keys())


def test_load_competitor_configs():
    config_path = Path("config/competitors.yaml")
    configs = load_competitor_configs(config_path)
    assert len(configs) == 6
    ids = {c.id for c in configs}
    assert "marazzi" in ids
    assert "emilceramica" in ids
    assert "ragno" in ids
    assert "florim" in ids
    assert "atlas_concord" in ids
    assert "iris_ceramica" in ids


def test_competitor_config_enabled():
    config_path = Path("config/competitors.yaml")
    configs = load_competitor_configs(config_path)
    for config in configs:
        assert config.enabled is True


def test_competitor_config_has_targets():
    config_path = Path("config/competitors.yaml")
    configs = load_competitor_configs(config_path)
    for config in configs:
        assert config.targets is not None
        assert config.base_url.startswith("https://")


def test_competitor_agent_classes_resolvable():
    config_path = Path("config/competitors.yaml")
    configs = load_competitor_configs(config_path)
    for config in configs:
        agent_class = AGENT_REGISTRY.get(config.agent_class)
        assert agent_class is not None, f"Missing agent class: {config.agent_class}"
        # Should be instantiable
        agent = agent_class(config)
        assert agent.config.id == config.id
