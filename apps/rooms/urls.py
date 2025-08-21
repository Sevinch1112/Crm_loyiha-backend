from django.urls import path
from . import views

urlpatterns = [
    # Rooms
    path('rooms/', views.RoomListCreateView.as_view(), name='room_list_create'),
    path('rooms/<int:pk>/', views.RoomDetailView.as_view(), name='room_detail'),
    path('rooms/available/list/', views.available_rooms, name='available_rooms'),
    path('rooms/statistics/overview/', views.room_statistics, name='room_statistics'),
    
    # Room Bookings
    path('room-bookings/', views.RoomBookingListCreateView.as_view(), name='room_booking_list_create'),
    path('room-bookings/<int:pk>/', views.RoomBookingDetailView.as_view(), name='room_booking_detail'),
    path('room-bookings/check-availability/', views.check_room_availability, name='check_room_availability'),
]
