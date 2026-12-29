from datetime import date
from rest_framework import serializers
from .models import WebkassaCTO, WebkassaCashRegister
from apps.companies.models import Company


class WebkassaCTOSerializer(serializers.ModelSerializer):
    class Meta:
        model = WebkassaCTO
        fields = ('id', 'name', 'created_at')


class WebkassaCashRegisterSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source='company.company_name', read_only=True, default='')
    company_place_name = serializers.CharField(source='company.place_name', read_only=True, default='')
    company_city = serializers.CharField(source='company.city', read_only=True, default='')
    company_software_type = serializers.CharField(source='company.software_type', read_only=True, default='')
    company_node_type = serializers.CharField(source='company.node_type', read_only=True, default='')
    company_bin = serializers.CharField(source='company.bin', read_only=True, default='')
    days_remaining = serializers.SerializerMethodField()

    class Meta:
        model = WebkassaCashRegister
        fields = (
            'id', 'is_active', 'cto', 'name', 'serial_number', 'login', 'status', 'ofd',
            'bin_iin', 'organization', 'expires_at', 'company',
            'company_name', 'company_place_name', 'company_city',
            'company_software_type', 'company_node_type', 'company_bin',
            'auto_matched', 'comment', 'days_remaining',
            'created_at', 'updated_at'
        )

    def get_days_remaining(self, obj):
        if not obj.expires_at:
            return None
        return (obj.expires_at - date.today()).days

    def validate_serial_number(self, value):
        cleaned = (value or '').strip()
        if not cleaned:
            raise serializers.ValidationError('Укажите заводской (SWK) номер кассы.')
        qs = WebkassaCashRegister.objects.filter(serial_number__iexact=cleaned)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(f'Касса с номером «{cleaned}» уже существует в реестре.')
        return cleaned

    def validate_name(self, value):
        cleaned = (value or '').strip()
        if not cleaned:
            raise serializers.ValidationError('Укажите название кассы.')
        return cleaned

    def _sync_cto_directory(self, cto_name):
        cleaned = (cto_name or '').strip()
        if cleaned:
            WebkassaCTO.objects.get_or_create(name=cleaned)

    def create(self, validated_data):
        for field in ('cto', 'login', 'status', 'ofd', 'bin_iin', 'organization', 'comment'):
            if field in validated_data and isinstance(validated_data[field], str):
                validated_data[field] = validated_data[field].strip()
        self._sync_cto_directory(validated_data.get('cto', ''))
        return super().create(validated_data)

    def update(self, instance, validated_data):
        for field in ('cto', 'login', 'status', 'ofd', 'bin_iin', 'organization', 'comment'):
            if field in validated_data and isinstance(validated_data[field], str):
                validated_data[field] = validated_data[field].strip()
        if 'cto' in validated_data:
            self._sync_cto_directory(validated_data.get('cto', ''))
        return super().update(instance, validated_data)
