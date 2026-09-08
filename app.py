import sys

import cipher_esport as _cipher_esport
from cipher_esport import *


_package_get_db_connection = get_db_connection


def _get_db_connection_bridge():
    current = sys.modules[__name__].__dict__.get('get_db_connection')
    if current is not _get_db_connection_bridge:
        return current()
    return _package_get_db_connection()


get_db_connection = _get_db_connection_bridge
for _module_name in ('auth', 'admin', 'events', 'helper_func', 'public', 'user'):
    getattr(_cipher_esport, _module_name).get_db_connection = _get_db_connection_bridge

load_dotenv()

if __name__ == '__main__':
    app.run(
        host=os.getenv('HOST', '127.0.0.1'),
        port=int(os.getenv('APP_PORT', '5000')),
        debug=True,
    ) 