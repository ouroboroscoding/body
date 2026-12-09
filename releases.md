# body_oc releases

## 2.3.3
- Added optional `pre_request` and `post_request` hooks on `Service`. If
  defined, they are detected at startup and run around every
  `Service.request` call. `pre_request` may return a `Response` to skip the
  noun method; `post_request` may return a `Response` to replace it.
- Added `ActionType` to body so the following works
  `from body import ActionType`

## 2.3.2
- Removed session info from errors.
- CORS allowlist regex is now end-anchored.
- `url_allowed` matches hostname only (not raw netloc), rejects `\`, `%5c`,
  whitespace/controls, and userinfo so browser `\`→`/` URL tricks cannot
  bypass the allowlist. CORS origins use the same helper.
- `config.body.rest.cookie` is now an object:
  `{ "name": "...", "samesite": "Strict"|"Lax"|"None" }` (`samesite` optional,
  default `Strict`). `true` / `false` still work as before.
- Added `body.allowed`, shared Origin allowlist from `config.body.rest.allowed`
- `Service.check_data` coerces a non-dict payload to `{}` so missing fields
  are reported as `DATA_FIELDS` instead of raising `TypeError`.

## 2.3.1
- Fixed bugs in external module do to 2.3.0 changes.

## 2.3.0
- Added logging by each service and REST.
- Switched service requests to being passed a `Request` instance instead
of a `jobject` instance.
- Switched REST from requiring instances of `Service` to being passed the
classes themselves for tighter control over the process.
- Switched REST from being passed options to having them pulled from `config`.
- Switched `Service.rest()` method from an instance (self) method to a class
method to match REST requirements.

## 2.2.3
- Added ability to read sessions through a cookie value instead of just the
`Authorization` header. Allows avoiding XSS attacks in browser based clients.
- Verbose mode now prints out info about calling / returning requests from
different services inside the same app. Previously only REST requests were
printed.
- Deprecated setting cors (allowed), lists, monitor, and versbose mode in REST,
values now come from `config.body.rest` to standardise across all code that 
uses them.

## 2.2.2
- Switched from `gunicorn` to `gevent` to reduce memory use and more closely
align with the principles of microservices.
- Added `/__monitor` method to see pool of workers available in realtime.

## 2.2.1
- Added `additional_routes` static member variable to `Service` class. Children
of `Service` can update the variable to let `REST` know to load these additional
routes as normal `bottle` routes, including any service prefix. They will be
loaded as routes after the regular service routes, so be careful not to
accidently overwrite any existing routes.

## 2.2.0
- Removed docs and body-docs script, currently being worked on in an independant
module called `body_docs`.
- Added a system for adding key / value pairs to requests that can be passed
directly, or via X-* headers.
- Removed the ability to set headers and access bottle.request / bottle.response
in order to decouple Body and the requests from knowing they are being called
via HTTP, or from within the same process, or any other way created in the
future.

## 2.1.2
- Fixed issue with using `__list` in multi-service script where only the first
service had the correct url assigned.

## 2.1.1
- Made a fix for the URI generated to map internal service instance nouns. Prior
to this fix, it was only possible to run multiple services in a single node if
they didn't interact with each other.

## 2.1.0
- Removed `register_services` as data is generated automatically.
- Added `rest` method on `Service` to automatically create a `REST` instance
using the instance of the `Service`.

## 2.0.3
- Updated LICENSE.
- Added `EMPTY_TUUID` to `constants.py`
- Added `__all__` to `errors.py` that exports everything that's an int.
- `body-docs` will now allow single spaces in section names, and those spaces
are replaced with underscores in the returned parser object.
- `body-docs` will now ignore any line that starts with - and ends with -, good
for marking lines which look like sections but aren't.

## 2.0.2
- Added the `check_data` method to `Service`.
- Added the `body-doc` cli script to generate rest documentation for `Service`s.

## 2.0.1
- Added check in rest to make sure "allowed" domains is a list.
- Fixed bug in init where .id() was being called on the session instead of
.key().