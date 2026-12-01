{% macro observation_key() -%}
to_hex(sha256(to_json_string(struct(run_id, repository, entity_id))))
{%- endmacro %}
