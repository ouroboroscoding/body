# coding=utf8
"""Auth(orization) Cookie

Allows setting, getting, and clearing the cookie associated with authorization
"""
from __future__ import annotations

__author__		= "Chris Nasr"
__copyright__	= "Ouroboros Coding Inc."
__email__		= "chris@ouroboroscoding.com"
__created__		= "2026-10-21"

__all__ = [ 'clear', 'name', 'set' ]

# Ouroboros imports
import config
from tools import combine
import undefined

# Python imports
from copy import copy

# Pip imports
import bottle

# Local imports
from body.constants import SECONDS_365_DAYS

# Default config
_DEFAULT_CONF = {
	'name': 'session',
	'samesite': 'Strict',
}

# Local variable
_conf = undefined

def _load_conf():
	global _conf
	val = config.body.rest.cookie(False)
	if isinstance(val, bool):
		_conf = val and copy(_DEFAULT_CONF) or False
	elif isinstance(val, str) and val:
		_conf = combine(_DEFAULT_CONF, { 'name': val })
	elif isinstance(val, dict):
		_conf = combine(_DEFAULT_CONF, val)
	else:
		raise ValueError(
			f'{str(val)} ({type(val).__name__}) is not a valid '
			'config.body.rest.cookie value'
		)

# Load / reload cookie name
config.on_reload(_load_conf)
_load_conf()

def clear():
	"""Clear

	Deletes the cookie for the session
	"""

	# If we have no cookie
	if _conf is False:
		return

	# Delete the cookie
	bottle.response.set_cookie(
		_conf['name'],
		'',
		max_age = 0,
		path = '/',
		secure = True,
		samesite = _conf['samesite'],
		httponly = True
	)

def get():
	"""Get

	Gets the value of the cookie if we have cookies enabled and the value
	exists

	Returns:
		str | None
	"""

	# If we have no cookie
	if _conf is False:
		return None

	# Return the value
	return bottle.request.cookies.get(_conf['name'], None)

def name():
	"""Name

	Gets the name of the cookie, else False

	Returns:
		str | False
	"""
	return _conf and _conf['name'] or False

def set(key, ttl):
	"""Set

	Sets the httpOnly cookie for the session

	Arguments:
		key (str): The session key
		ttl (uint): The time to live for the cookie
	"""

	# If we have no cookie
	if _conf is False:
		return

	# If the ttl is 0
	iTTL = ttl or SECONDS_365_DAYS

	# Set the cookie in bottle
	bottle.response.set_cookie(
		_conf['name'],
		key,
		max_age = iTTL,
		path = '/',
		secure = True,
		samesite = _conf['samesite'],
		httponly = True
	)