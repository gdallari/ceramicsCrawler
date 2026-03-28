from ceramics_crawler.agents.competitors.marazzi import MarazziAgent
from ceramics_crawler.agents.competitors.emilceramica import EmilceramicaAgent
from ceramics_crawler.agents.competitors.ragno import RagnoAgent
from ceramics_crawler.agents.competitors.florim import FlorimAgent
from ceramics_crawler.agents.competitors.atlas_concord import AtlasConcordAgent
from ceramics_crawler.agents.competitors.iris_ceramica import IrisCeramicaAgent

AGENT_REGISTRY: dict[str, type] = {
    "MarazziAgent": MarazziAgent,
    "EmilceramicaAgent": EmilceramicaAgent,
    "RagnoAgent": RagnoAgent,
    "FlorimAgent": FlorimAgent,
    "AtlasConcordAgent": AtlasConcordAgent,
    "IrisCeramicaAgent": IrisCeramicaAgent,
}

__all__ = [
    "AGENT_REGISTRY",
    "MarazziAgent",
    "EmilceramicaAgent",
    "RagnoAgent",
    "FlorimAgent",
    "AtlasConcordAgent",
    "IrisCeramicaAgent",
]
