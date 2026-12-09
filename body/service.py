# coding=utf8
""" Service

Holds the class used to create services that can be started as rest apps
"""

__author__		= "Chris Nasr"
__copyright__	= "Ouroboros Coding Inc."
__email__		= "chris@ouroboroscoding.com"
__created__		= "2023-03-15"

__all__ = [ 'Service' ]

# Ouroboros imports
from tools import evaluate
import undefined

# Python imports
import abc
from collections.abc import Callable
import re
from typing import List

# Module imports
from body.errors import (
	DATA_FIELDS, SERVICE_ACTION, SERVICE_NO_DATA, SERVICE_NO_META,
	SERVICE_NO_SESSION, SERVICE_NO_SUCH_NOUN
)
from body.external import register_service
from body.info import service_info
from body.logging import close_logger, create_logger, log, LogLevel
from body.request import Request, RequestException
from body.response import Error, Response, ResponseException
from body.shared import ActionType

class Service(abc.ABC):
	"""Service

	The object to build all services from
	"""

	__noun_regex = re.compile(
		r'([a-z]+(?:_[a-z]+)*)_(create|delete|read|update)'
	)
	"""Regular Expression to match to valid service noun method"""

	additional_routes: List[tuple] | None = None
	"""Additional Routes

	Additional URIs can be passed to the server to handle things outside of
	the Service architecture.

	class SomeService(Service):
		pass

	def custom():
		return "<html />"

	SomeService.additional_routes = [ ( '/custom', 'GET', custom ) ]
	"""

	__member_to_error = {
		'data': SERVICE_NO_DATA,
		'meta': SERVICE_NO_META,
		'session': SERVICE_NO_SESSION
	}
	"""Maps missing request member calls to error codes"""

	def __init__(self):
		"""Constructor

		Initialises the service

		Returns:
			Service
		"""

		# Create the logger
		create_logger(self._service_name)

		# Logging
		self.log(LogLevel.DEBUG, 'initialising')

		# Register it with external requests
		register_service(self)

		# Init the list of available methods
		self._requests = { }

		# Go through all the methods found on the service
		for method in dir(self):

			# Check the format of the method name
			oMatch = self.__noun_regex.match(method)

			# If it's a match
			if oMatch:

				# Generate the URL
				sUri = oMatch.group(1).replace('_', '/')

				# Store the url and action
				try:
					self._requests[sUri][oMatch.group(2)] = getattr(self, method)
				except KeyError:
					self._requests[sUri] = {
						oMatch.group(2): getattr(self, method)
					}

		# Track optional pre/post request hooks if the service defines them
		fPre = getattr(self, 'pre_request', None)
		self._pre_request = fPre if callable(fPre) else None
		fPost = getattr(self, 'post_request', None)
		self._post_request = fPost if callable(fPost) else None

		# Call reset
		self.reset()

	def __init_subclass__(cls, **kwargs):
		"""Init Subclass

		Handles setting up sub/child class information on definition
		"""

		# Call the parent method
		super().__init_subclass__(**kwargs)

		# Set the service name
		cls._service_name = cls.__name__.lower()

	@staticmethod
	def check_data(data: dict, fields: list):
		"""Check Data

		Checks if `fields` are set in the `data` dictionary. Raises a \
		DATA_FIELDS ResponseException if any of the `fields` or sub-fields are \
		missing

		\# Check '_id' and 'name' exist in req.data

		check_data(req.data, [ '_id', 'name' ])

		\# Check '_id' and 'record.name' exist in req.data

		check_data(req.data, [ '_id', { 'record': [ 'name' ]} ])

		\# Check 'record.name', and 'options.raw' exist in req.data

		check_data(req.data, {
			'record': [ 'name' ],
			'options': [ 'raw' ]
		})

		Arguments:
			data (dict): The dict to check for missing fields
			fields (list | dict): The list of fields to check for

		Raises:
			ResponseException
		"""

		# Non-object payload → empty dict so field checks report as missing
		if not isinstance(data, dict):
			data = { }

		# Check the data
		try:
			evaluate(data, fields)
		except ValueError as e:
			raise ResponseException(error = (
				DATA_FIELDS,
				[ [ f, 'missing' ] for f in e.args ]
			))

	def log(self, level: LogLevel, msg: str, data: any = undefined):
		"""Log

		Writes a message to the log or stdout. If data is passed, it will be
		converted to easily human readable output if sent to stdout, otherwise
		be printed on one line to keep log files easily parsable.

		Arguments:
			level (LogLevel): The level of the log message
			msg (str): The message to write to the log
			data (any): Data that will be converted to JSON and appended to the
				message
		"""
		log(self._service_name, level, msg, data)

	def request(self, noun: str, action: ActionType, req: Request) -> Response:
		"""Request

		Called with a noun / action in order to call the appropriate method
		associated. Created to simplify and standardise calls whether from
		internal instances or from REST requests.

		If the service defines `pre_request`, it is called first with the same
		noun, action, and req. A returned Response short-circuits the real
		request (and any `post_request`). Otherwise the noun method runs, then
		`post_request` if defined, which may replace the Response.

		Arguments:
			noun (str): The noun being called in the request
			action (ActionType): The type of request being made
			req (Request): The associated request data

		Raises:
			ResponseException

		Returns:
			Response
		"""

		# Logging
		self.log(LogLevel.INFO, f'REQUEST {action} {noun}', req.loggable())

		# No response yet; pre_request may supply one and skip the request
		response = None

		# Optional pre_request hook
		if self._pre_request:

			# Try to call the hook
			try:
				result = self._pre_request(noun, action, req)

				# A Response short-circuits the real request
				if isinstance(result, Response):
					response = result

			# If we got a request member error
			except RequestException as e:
				response = Error(self.__member_to_error[e.args[0]])

			# If we got a response exception, treat it as a short-circuit
			except ResponseException as e:
				response = e.args[0]

		# If pre_request did not short-circuit, run the real request
		if response is None:

			# Init, no function
			f = None

			# Try to find the method
			try:
				f = self._requests[noun][action]

			# If we got a KeyError
			except KeyError as e:
				if e.args[0] == noun:
					response = Error(SERVICE_NO_SUCH_NOUN)
				elif e.args[0] == action:
					response = Error(SERVICE_ACTION)
				else:
					raise e

			# If we have a function
			if f:

				# Try to call the method
				try:
					response = f(req)

				# If we got a request member error
				except RequestException as e:
					response = Error(self.__member_to_error[e.args[0]])

				# If we got a response exception, return the Response
				except ResponseException as e:
					response = e.args[0]

			# Optional post_request hook
			if self._post_request:

				# Try to call the hook
				try:
					result = self._post_request(noun, action, req, response)

					# A Response replaces the request's response
					if isinstance(result, Response):
						response = result

				# If we got a request member error
				except RequestException as e:
					response = Error(self.__member_to_error[e.args[0]])

				# If we got a response exception, use that Response
				except ResponseException as e:
					response = e.args[0]

		# Logging
		self.log(LogLevel.INFO, f'RESPONSE {action} {noun}', response.to_dict())

		# Return the response
		return response

	@abc.abstractmethod
	def reset(self):
		"""Reset

		Called when the system has been reset, usually by loading new data that
		the instance will need to process/reprocess

		Returns:
			None
		"""
		raise NotImplementedError('Must implement the "reset" method')

	@classmethod
	def service_name(cls) -> str:
		"""Service Name

		Returns the name of the service, which is just the class name in all
		lowercase.

		Returns:
			str
		"""
		return cls._service_name

	def shutdown(self):
		"""Shutdown

		Should be called when the Service is no longer needed, either before
		it is removed from memory, or before the interpreter closes completed
		"""

		# Logging
		self.log(LogLevel.DEBUG, 'shutting down')

		# Shut down the logger
		close_logger(self._service_name)
		self._logger = None

	@classmethod
	def rest(cls, on_errors: Callable | None = None):
		"""Rest

		Creates a REST instance using the service as the only internally
		accessible one.

		Arguments:
			on_errors (callable): An optional callback for when a service
				request crashes
		"""

		# Get the service info
		dInfo = service_info(cls._service_name)

		# Import REST only when we need it
		from body.rest import REST

		# Create the REST server using the Client instance and run it
		REST(
			services = [ cls ],
			on_errors = on_errors
		).run(
			host = dInfo['host'],
			port = dInfo['port'],
			workers = dInfo['workers'],
			timeout = 'timeout' in dInfo and dInfo['timeout'] or 30
		)