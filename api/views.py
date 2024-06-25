import json

from rest_framework import views, viewsets, renderers
from rest_framework.response import Response

from api.serializers import UserSerializer, GroupSerializer
# from journal.models import Journal





from django.contrib.auth.models import User, Group
from rest_framework import viewsets
from rest_framework import permissions


class UserViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows users to be viewed or edited.
    """
    queryset = User.objects.all().order_by('-date_joined')
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]


class GroupViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows groups to be viewed or edited.
    """
    queryset = Group.objects.all()
    serializer_class = GroupSerializer
    permission_classes = [permissions.IsAuthenticated]


# class SampleView(views.APIView):
#
#     def get(self, request):
#         data = [{"likes": 10, "comments": 0}, {"likes": 4, "comments": 23}]
#         results = SampleSerializer(data, many=True).data
#         return Response(results)
#

from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import permissions
#
#
# class JournalViewSet(viewsets.ModelViewSet):
#
#     """
#     This viewset automatically provides `list`, `create`, `retrieve`,
#     `update` and `destroy` actions.
#
#     Additionally we also provide an extra `highlight` action.
#     """
#
#     queryset = Journal.objects.all()
#     serializer_class = JournalSerializer
#     permission_classes = [permissions.IsAuthenticated]
#
#     @action(detail=True, renderer_classes=[renderers.StaticHTMLRenderer])
#     def show_command_json(self, request, *args, **kwargs):
#         obj = self.get_object()
#         json_str = json.dumps(obj.command, indent=2)
#         return Response(json_str, content_type='application/json')
#
#     # def perform_create(self, serializer):
#     #     serializer.save(owner=self.request.user)
#
#


# TODO: if you use these, the submitted JSON most have a "command" top-level key.
# TODO: also this method is raw -- does not gather all record inputs such as created_at or state.
# @api_view(['GET', 'POST'])
# def journal_list(request):
#
#     """
#     List all code snippets, or create a new snippet.
#     """
#
#     if request.method == 'GET':
#         journals = Journal.objects.all()
#         serializer = JournalSerializer(journals, many=True)
#         return Response(serializer.data)
#
#     elif request.method == 'POST':
#         # request.data['command'] = request.data
#         # request.data['command'] = json.dumps(request.data)
#         serializer = JournalSerializer(data=request.data)
#
#         if serializer.is_valid():
#             serializer.save()
#             return Response(serializer.data, status=status.HTTP_201_CREATED)
#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# @api_view(['GET', 'PUT', 'DELETE'])
# def journal_detail(request, pk):
#
#     """
#     Retrieve, update or delete a code snippet.
#     """
#
#     try:
#         snippet = Journal.objects.get(pk=pk)
#     except Journal.DoesNotExist:
#         return Response(status=status.HTTP_404_NOT_FOUND)
#
#     if request.method == 'GET':
#         serializer = JournalSerializer(snippet)
#         return Response(serializer.data)
#
#     elif request.method == 'PUT':
#         serializer = JournalSerializer(snippet, data=request.data)
#         request.data['command'] = request.data
#
#         if serializer.is_valid():
#             serializer.save()
#             return Response(serializer.data)
#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
#
#     elif request.method == 'DELETE':
#         snippet.delete()
#         return Response(status=status.HTTP_204_NO_CONTENT)
