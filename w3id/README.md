# w3id.org registration

All identifiers in this repository use `https://w3id.org/changemappers/` so they can outlive any single host. w3id.org only redirects; it hosts nothing. Until the redirect below is registered, these IRIs do not resolve, although they are already stable identifiers.

## Registering

1. Fork https://github.com/perma-id/w3id.org.
2. Copy [`.htaccess`](.htaccess) to `changemappers/.htaccess` in the fork, and add a `changemappers/README.md` that names at least one maintainer with a GitHub account.
3. Open a pull request. The w3id maintainers review and merge it, usually within days.

## What resolves where

| IRI | Redirects to |
|---|---|
| `/changemappers/ontology/context.jsonld` | JSON-LD context |
| `/changemappers/schemas/…/<type>.schema.json` | JSON Schemas |
| `/changemappers/schema` | LinkML schema (YAML) |
| `/changemappers/ontology/<Class>` | class page in `docs/ontology/`, or OWL (Turtle) for RDF clients |
| `/changemappers/ontology/rdg/<id>`, `functions/<id>`, `scales/<id>` | SKOS concept scheme |
| `/changemappers/ontology/shapes` | SHACL shapes |
| `/changemappers/id/<uuid>` | the RDF dump, until the API is deployed and can serve single records |

When the API is deployed, change the `id/` rule to point at its record endpoint.
