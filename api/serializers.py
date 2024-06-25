
# from journal.models import Journal
from django.contrib.auth.models import User, Group
from rest_framework import serializers


# class JournalSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = Journal
#         # fields = '__all__'
#         fields = ['url', 'id', 'created_at', 'state', 'command']


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['url', 'username', 'email', 'groups']


class GroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = Group
        fields = ['url', 'name']


#
# class SampleSerializer(serializers.Serializer):
#     """
#
#     """
#
#     def create(self, validated_data):
#         pass
#
#     def update(self, instance, validated_data):
#         pass
#
#     comments = serializers.IntegerField()
#     likes = serializers.IntegerField()
#
#
# # create a serializer
# class CommentSerializer(serializers.Serializer):
#
#     # initialize fields
#     email = serializers.EmailField()
#     content = serializers.CharField(max_length=200)
#     created = serializers.DateTimeField()
#
#     def create(self, validated_data):
#         pass
#
#     def update(self, instance, validated_data):
#         pass
#
#
# # import datetime object
# from datetime import datetime
#
#
# # create a class
# class Comment(object):
#     def __init__(self, email, content, created=None):
#         self.email = email
#         self.content = content
#         self.created = created or datetime.now()
#
#
# # create a object
# comment = Comment(email='leila@example.com', content='foo bar')
# serializer = CommentSerializer(comment)
# data = serializer.data
#
#
# class CommandSerializer(serializers.Serializer):
#     id = serializers.IntegerField(read_only=True)
#     driver_name = serializers.CharField(required=False, allow_blank=True)
#     command = serializers.JSONField(read_only=False)
#
#     def create(self, validated_data):
#         """
#         Create and return a new `Snippet` instance, given the validated data.
#         """
#         return Cmd(**validated_data)
#
#     def update(self, instance, validated_data):
#         """
#         Update and return an existing `Snippet` instance, given the validated data.
#         """
#         # instance.title = validated_data.get('title', instance.title)
#         # instance.code = validated_data.get('code', instance.code)
#         # instance.linenos = validated_data.get('linenos', instance.linenos)
#         # instance.language = validated_data.get('language', instance.language)
#         # instance.style = validated_data.get('style', instance.style)
#         # instance.save()
#         return instance
#

# class JournalSerializer(serializers.ModelSerializer):
#
#     class Meta:
#         model = Journal
#         fields = ['id', 'command']



