from cipher_esport import *
load_dotenv()

if __name__ == '__main__':
    app.run(
        host=os.getenv('HOST', '127.0.0.1'),
        port=int(os.getenv('APP_PORT', '5000')),
        debug=True,
    ) 