Upload must return 401 and accepted false for missing or empty token, otherwise 201 and accepted true. Payload is a dictionary of strings.

Upload clients must send a trace identifier in transport headers.
