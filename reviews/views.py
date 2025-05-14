from django.shortcuts import render, get_object_or_404
from django.db.models import Avg, Count
from rest_framework import viewsets, permissions, status, mixins
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.authentication import TokenAuthentication
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from .models import Review
from .serializers import ReviewSerializer, ServiceReviewsSerializer
from services.models import Service

class IsReviewOwnerOrReadOnly(permissions.BasePermission):
    """
    Custom permission to only allow owners of a review to modify it
    """
    def has_object_permission(self, request, view, obj):
        # Read permissions are allowed to any request,
        # so we'll always allow GET, HEAD or OPTIONS requests
        if request.method in permissions.SAFE_METHODS:
            return True

        # Write permissions are only allowed to the owner of the review
        return obj.user == request.user

@method_decorator(csrf_exempt, name='dispatch')
class ReviewViewSet(mixins.CreateModelMixin,
                    mixins.RetrieveModelMixin,
                    mixins.DestroyModelMixin,
                    mixins.ListModelMixin,
                    mixins.UpdateModelMixin,
                    viewsets.GenericViewSet):
    """
    API endpoint that allows users to create, update, view and delete reviews.
    """
    serializer_class = ReviewSerializer
    authentication_classes = [TokenAuthentication]
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsReviewOwnerOrReadOnly]
    
    def get_queryset(self):
        """
        This view returns reviews based on query params.
        If service_id is provided, returns reviews for that service.
        Otherwise, returns all reviews.
        """
        queryset = Review.objects.all()
        
        # Filter by service if service_id is provided
        service_id = self.request.query_params.get('service_id', None)
        if service_id is not None:
            queryset = queryset.filter(service_id=service_id)
            
        # Filter by user if user_id is provided
        user_id = self.request.query_params.get('user_id', None)
        if user_id is not None:
            queryset = queryset.filter(user_id=user_id)
            
        return queryset
    
    @action(detail=False, methods=['get'])
    def service_reviews(self, request):
        """
        Get all reviews for a specific service with average rating
        """
        service_id = request.query_params.get('service_id', None)
        if service_id is None:
            return Response(
                {"detail": "service_id query parameter is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        service = get_object_or_404(Service, pk=service_id)
        reviews = Review.objects.filter(service=service)
        
        # Calculate average rating and count
        stats = reviews.aggregate(
            avg_rating=Avg('rating'),
            review_count=Count('id')
        )
        
        # Create response data
        data = {
            'service_id': service.id,
            'service_title': service.title,
            'avg_rating': stats['avg_rating'] or 0.0,
            'review_count': stats['review_count'],
            'reviews': reviews
        }
        
        serializer = ServiceReviewsSerializer(data)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def my_service_review(self, request):
        """
        Get the authenticated user's review for a specific service
        """
        if not request.user.is_authenticated:
            return Response(
                {"detail": "Authentication required"},
                status=status.HTTP_401_UNAUTHORIZED
            )
            
        service_id = request.query_params.get('service_id', None)
        if service_id is None:
            return Response(
                {"detail": "service_id query parameter is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        service = get_object_or_404(Service, pk=service_id)
        try:
            review = Review.objects.get(service=service, user=request.user)
            serializer = ReviewSerializer(review)
            return Response(serializer.data)
        except Review.DoesNotExist:
            return Response(
                {"detail": "You have not reviewed this service yet"},
                status=status.HTTP_404_NOT_FOUND
            )
    
    def create(self, request, *args, **kwargs):
        """
        Create a review if the user hasn't already reviewed this service
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)
    
    def update(self, request, *args, **kwargs):
        """
        Update a review if the user is the owner
        """
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)

        if getattr(instance, '_prefetched_objects_cache', None):
            # If 'prefetch_related' has been applied to a queryset, we need to
            # forcibly invalidate the prefetch cache on the instance.
            instance._prefetched_objects_cache = {}

        return Response(serializer.data)
    
    def destroy(self, request, *args, **kwargs):
        """
        Delete a review if the user is the owner
        """
        instance = self.get_object()
        self.perform_destroy(instance)
        return Response(status=status.HTTP_204_NO_CONTENT)
