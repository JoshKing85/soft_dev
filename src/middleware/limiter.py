from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

''' """Limit requests to designated routes based on the client's IP address."""'''
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[]
)