# Identifier redirects

Every identifier in this repository lives under `https://changemappers.org/opendata/`:

| IRI | Resolves to |
|---|---|
| `/opendata/ontology/context.jsonld` | JSON-LD context, served as `application/ld+json` |
| `/opendata/schemas/…/<type>.schema.json` | JSON Schemas |
| `/opendata/schema` | LinkML schema (YAML) |
| `/opendata/ontology/<Class>` | class page in `docs/ontology/`, or OWL (Turtle) for RDF clients |
| `/opendata/ontology/<property>` and `/opendata/ontology` | ontology index, or OWL for RDF clients |
| `/opendata/ontology/rdg/<id>`, `functions/<id>`, `scales/<id>` | SKOS concept scheme |
| `/opendata/ontology/shapes` | SHACL shapes |
| `/opendata/id/<uuid>` | the RDF dump, until the API is deployed and can serve single records |

## Deploying

changemappers.org is served by nginx on the VPS behind Cloudflare. To enable the identifiers:

1. Copy [`nginx-opendata.conf`](nginx-opendata.conf) to `/etc/nginx/snippets/changemappers-opendata.conf` on the VPS.
2. Add `include /etc/nginx/snippets/changemappers-opendata.conf;` inside the `server` block for `changemappers.org`.
3. Run `nginx -t`, then `systemctl reload nginx`.
4. Check: `curl -sI https://changemappers.org/opendata/ontology/context.jsonld` should return `200` with `content-type: application/ld+json`, and `curl -sI https://changemappers.org/opendata/ontology/Cause` a `303`.

The existing hub page at `/opendata/` is unaffected: the rules use regex and exact locations, which nginx checks before a plain `location /opendata/` prefix. If that block uses `location ^~ /opendata/`, change it to `location /opendata/` or the rules here never match.

When the API is deployed, point the `/opendata/id/` rule at its record endpoint.
