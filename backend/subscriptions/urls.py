"""URL configuration for subscriptions app."""

from django.urls import path
from . import views

app_name = 'subscriptions'

urlpatterns = [
    # Usage statistics
    path('usage/', views.UsageStatsView.as_view(), name='usage-stats'),

    # Excess data information (after downgrade)
    path('excess-data/', views.ExcessDataView.as_view(), name='excess-data'),

    # Subscription details
    path('me/', views.SubscriptionDetailView.as_view(), name='subscription-detail'),

    # DodoPayments integration (Phase 6 - placeholders)
    path('create-checkout/', views.CreateCheckoutSessionView.as_view(), name='create-checkout'),
    path('webhook/', views.WebhookView.as_view(), name='webhook'),
    path('cancel/', views.CancelSubscriptionView.as_view(), name='cancel'),
    path('billing-portal/', views.BillingPortalView.as_view(), name='billing-portal'),
]
