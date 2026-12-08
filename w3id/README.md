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

## A better redirect target: GitHub Pages

The rules point at `raw.githubusercontent.com`, which serves every file as `text/plain`. Strict JSON-LD 1.1 processors may refuse a remote context with that media type, and browsers show Turtle as plain text. GitHub Pages serves `.jsonld` as `application/ld+json` and `.ttl` as `text/turtle`. If the maintainers enable Pages for this repository, change `RAW` in `.htaccess` to the Pages address before submitting.
