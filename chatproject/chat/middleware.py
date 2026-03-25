from django.utils import translation
class UserLanguageMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        try:
            lang = request.session.get('django_language')
            if lang:
                translation.activate(lang)
                request.LANGUAGE_CODE = lang

            response = self.get_response(request)
            return response

        except Exception:
            # prevent crash on cancelled requests
            return self.get_response(request)