from rest_framework.routers import SimpleRouter
from .views import DeviceViewSet

router = SimpleRouter()

router.register(
    r"devices",
    DeviceViewSet,
    basename="device"
)

urlpatterns = router.urls