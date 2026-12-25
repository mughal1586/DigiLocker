from django.http import HttpResponse


def index(request):
    return HttpResponse('Contacts placeholder (M7).')
