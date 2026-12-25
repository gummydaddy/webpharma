from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from common.responses import error_response, success_response

from .models import User
from .serializers import RegisterSerializer, SendOTPSerializer, UserSerializer, VerifyOTPSerializer
from .services import issue_otp, register_pharmacy_owner, verify_otp


class RegisterView(APIView):
    permission_classes = (AllowAny,)

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user, pharmacy = register_pharmacy_owner(**serializer.validated_data, request=request)
        refresh = RefreshToken.for_user(user)
        return success_response(
            data={
                "user": UserSerializer(user).data,
                "pharmacy_id": str(pharmacy.id),
                "pharmacy_slug": pharmacy.slug,
                "verification_status": pharmacy.verification_status,
                "tokens": {
                    "access": str(refresh.access_token),
                    "refresh": str(refresh),
                },
            },
            message="Account and draft pharmacy created successfully.",
            http_status=status.HTTP_201_CREATED,
        )


class LoginView(TokenObtainPairView):
    permission_classes = (AllowAny,)


class RefreshView(TokenRefreshView):
    permission_classes = (AllowAny,)


class LogoutView(APIView):
    permission_classes = (IsAuthenticated,)

    def post(self, request):
        refresh_token = request.data.get("refresh")
        if refresh_token:
            try:
                token = RefreshToken(refresh_token)
                token.blacklist()
            except Exception:
                return error_response("Invalid refresh token.", http_status=status.HTTP_400_BAD_REQUEST)
        return success_response(message="Logged out successfully.")


class SendOTPView(APIView):
    permission_classes = (AllowAny,)

    def post(self, request):
        serializer = SendOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = User.objects.filter(email=serializer.validated_data["email"].lower()).first()
        if user:
            otp, _raw_code = issue_otp(user=user, purpose=serializer.validated_data["purpose"])
            # Production: dispatch _raw_code asynchronously via Celery SMS/email task. Never log it.
        return success_response(message="If the account exists, an OTP has been dispatched.")


class VerifyOTPView(APIView):
    permission_classes = (AllowAny,)

    def post(self, request):
        serializer = VerifyOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = User.objects.filter(email=serializer.validated_data["email"].lower()).first()
        if not user or not verify_otp(
            user=user,
            purpose=serializer.validated_data["purpose"],
            code=serializer.validated_data["code"],
        ):
            return error_response("Invalid or expired OTP.", http_status=status.HTTP_400_BAD_REQUEST)
        return success_response(message="OTP verified successfully.")


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    permission_classes = (IsAuthenticated,)

    def get_object(self):
        return self.request.user
