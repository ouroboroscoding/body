# coding=utf8
"""Allowed Origins

Shared Origin allowlist from `config.body.rest.allowed`, used by CORS and
by callers that need to validate absolute http(s) URLs.
"""
from __future__ import annotations

__author__		= "Chris Nasr"
__copyright__	= "Ouroboros Coding Inc."
__email__		= "chris@ouroboroscoding.com"
__created__		= "2026-11-21"

__all__ = [ 'load', 'pattern', 'url_allowed' ]

# Ouroboros imports
import config
import undefined

# Python imports
import re
from urllib.parse import urlparse

# Compiled once via load() / first use — matches hostname only (re.I)
_pattern = undefined

def _compile(allowed: str | list) -> re.Pattern:
	"""Compile

	Builds the hostname allowlist regex. Dots escaped, other regex kept,
	end-anchored with optional subdomain. Port is not part of the match;
	callers validate host via urlparse.hostname.
	"""

	# If it's a string
	if isinstance(allowed, str):
		sAllowed = str(allowed).replace('.', '\\.')

	# Else, if it's a list
	elif isinstance(allowed, list):

		# If we only have one
		if len(allowed) == 1:
			sAllowed = str(allowed[0]).replace('.', '\\.')

		# Else, convert the list into a grouping of possible values
		else:
			sAllowed = '(?:%s)' % '|'.join([
				str(s).replace('.', '\\.')
				for s in allowed
			])

	# Else, it's invalid
	else:
		raise RuntimeError(
			'config.body.rest.allowed must be a string or list of strings'
		)

	# End anchor so e.g. mydomain.com.evil.com cannot match mydomain.com
	return re.compile(f'^(?:.+\\.)?{sAllowed}$', re.I)

def load(allowed: str | list | bool | None = undefined) -> re.Pattern | None:
	"""Load

	Compiles and caches the allowlist pattern. Pass `allowed` explicitly
	(e.g. from REST startup) or omit to read `config.body.rest.allowed`.
	Empty / missing allowlist caches `None` (fail closed).

	Arguments:
		allowed (str | list | bool | None): Optional override

	Returns:
		re.Pattern | None
	"""
	global _pattern

	# If not passed, pull from config
	if allowed is undefined:
		allowed = config.body.rest({ 'allowed': False })['allowed']

	# Empty / false → nothing allowed
	if not allowed:
		_pattern = None
	else:
		_pattern = _compile(allowed)

	return _pattern

def pattern() -> re.Pattern | None:
	"""Pattern

	Returns the cached hostname regex, loading from config on first use.

	Returns:
		re.Pattern | None
	"""
	global _pattern

	# Lazy load once
	if _pattern is undefined:
		load()

	return _pattern

def url_allowed(url: str) -> bool:
	"""URL Allowed

	True if `url` is an absolute http(s) URL whose hostname matches the
	cached allowlist. Fail closed when no pattern is loaded.

	Rejects backslash / `%5c` (browser `\\`→`/` confusion), whitespace,
	controls, userinfo, and percent-encoded hostnames so raw `netloc`
	tricks cannot pass.

	Arguments:
		url (str): Absolute http(s) URL

	Returns:
		bool
	"""

	# Must be a non-empty string
	if not isinstance(url, str) or not url:
		return False

	# Reject parser / browser mismatches before urlparse
	if '\\' in url or '%5c' in url.lower():
		return False
	for ch in url:
		if ch.isspace() or ord(ch) < 32:
			return False

	# Parse and require http(s)
	oURL = urlparse(url)
	if oURL.scheme not in ('http', 'https'):
		return False

	# No userinfo (https://evil@allowed.com)
	if oURL.username is not None or oURL.password is not None:
		return False
	if '@' in (oURL.netloc or ''):
		return False

	# Hostname only — never raw netloc
	sHost = oURL.hostname
	if not sHost or '\\' in sHost or '%' in sHost:
		return False

	# Need a compiled pattern
	oPattern = pattern()
	if not oPattern:
		return False

	return bool(oPattern.match(sHost))
