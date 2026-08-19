from app.main import app

for route in app.routes:
    if hasattr(route, 'path'):
        print(getattr(route, 'methods', None), route.path)
    elif hasattr(route, 'routes'):
        for sub_route in route.routes:
            if hasattr(sub_route, 'path'):
                print(getattr(sub_route, 'methods', None), getattr(route, 'path', '') + sub_route.path)
