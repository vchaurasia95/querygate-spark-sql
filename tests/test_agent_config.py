from google.genai import types

from querygate import pipeline


def test_both_agents_get_strict_json_config():
    mv, ei = pipeline.build_agents()
    for agent in (mv, ei):
        cfg = agent.generate_content_config
        assert isinstance(cfg, types.GenerateContentConfig)
        assert cfg.temperature == 0.0
        assert cfg.top_p == 0.9
        assert cfg.top_k == 1
        assert cfg.response_mime_type == "application/json"
