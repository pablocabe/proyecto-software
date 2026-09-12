from src.web import create_app

if __name__== '__main__':
    app = create_app()
    #Agregue el use_reloader porque utilizamos Linux.
    app.run(debug=True, use_reloader=False) 