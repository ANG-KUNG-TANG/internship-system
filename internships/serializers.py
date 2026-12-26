from django.db import transaction
from rest_framework import serializers

from .models import StudentProfile, InternshipRequest


class StudentProfileSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(
        source='pk',
        read_only=True,
    )

    full_name = serializers.CharField(
        source='user.get_full_name',
        read_only=True,
    )

    email = serializers.EmailField(
        source='user.email',
        read_only=True,
    )

    class Meta:
        model = StudentProfile

        fields = [
            'id',
            'student_id',
            'full_name',
            'email',
            'gpa',
            'major',
        ]

        extra_kwargs = {
            'student_id': {
                'required': True,
                'allow_null': False,
            },
            'gpa': {
                'required': True,
                'allow_null': False,
            },
        }

    def validate_gpa(self, value):
        if value < 2.00:
            raise serializers.ValidationError(
                "GPA must be at least 2.00 to apply for an internship."
            )

        return value


class InternshipRequestSerializer(serializers.ModelSerializer):
    student_detail = StudentProfileSerializer(
        source='student',
        read_only=True,
    )

    student_name = serializers.ReadOnlyField(
        source='student.user.username'
    )

    class Meta:
        model = InternshipRequest

        fields = [
            'id',
            'student',
            'student_name',
            'student_detail',
            'company_name',
            'position',
            'start_date',
            'end_date',
            'status',
            'created_at',
        ]

        read_only_fields = [
            'id',
            'status',
            'created_at',
        ]

        extra_kwargs = {
            'student': {'required': False},
        }

    def validate(self, attrs):
        start_date = attrs.get(
            'start_date',
            getattr(self.instance, 'start_date', None),
        )

        end_date = attrs.get(
            'end_date',
            getattr(self.instance, 'end_date', None),
        )

        if start_date and end_date and end_date <= start_date:
            raise serializers.ValidationError({
                'end_date': (
                    "End date must be strictly after the start date."
                )
            })

        user = self.context['request'].user

        profile = StudentProfile.objects.filter(
            user=user
        ).first()

        if 'student' in attrs and attrs['student'] != profile:
            raise serializers.ValidationError({
                'student': 'You can only use your own profile.'
            })

        # Challenge A — Writable nested serializer
        changes = {}

        if 'student_detail' in self.initial_data:
            nested = StudentProfileSerializer(
                profile,
                data=self.initial_data['student_detail'],
                partial=profile is not None,
            )

            if not nested.is_valid():
                raise serializers.ValidationError({
                    'student_detail': nested.errors
                })

            changes = nested.validated_data
            attrs['student_detail'] = changes

        for field in ('student_id', 'major', 'gpa'):
            value = changes.get(
                field,
                getattr(profile, field, None),
            )

            if not value or (field == 'gpa' and value < 2):
                raise serializers.ValidationError({
                    'student_detail': {
                        field: 'Complete your student profile.'
                    }
                })

        attrs['student'] = profile

        return attrs

    def _save_profile(self, validated_data):
        changes = validated_data.pop(
            'student_detail',
            None,
        )

        if changes is not None:
            serializer = StudentProfileSerializer()

            if validated_data['student'] is None:
                validated_data['student'] = serializer.create({
                    **changes,
                    'user': self.context['request'].user,
                })
            else:
                serializer.update(
                    validated_data['student'],
                    changes,
                )

    @transaction.atomic
    def create(self, validated_data):
        self._save_profile(validated_data)

        return super().create(validated_data)

    @transaction.atomic
    def update(self, instance, validated_data):
        self._save_profile(validated_data)

        return super().update(instance, validated_data)