from django.shortcuts import render, get_object_or_404, redirect
from .models import Listing, Order, Review, Notification, Conversation, Message
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from .forms import SimpleRegisterForm, EmailLoginForm, EditProfileForm
from django.contrib.auth.decorators import login_required
from .forms import ListingForm
from django.contrib import messages
from django.contrib.auth.models import User
from django.db.models import Avg
from django.db.models import Q

from django.db.models import Q


def home(request):
    listings = Listing.objects.filter(is_active=True)

    if request.user.is_authenticated:
        listings = listings.exclude(seller=request.user)

    query = request.GET.get('q')
    if query:
        listings = listings.filter(
            Q(title__icontains=query) | Q(description__icontains=query)
        )

    selected_tags = request.GET.getlist('tags')
    if selected_tags:
        listings = listings.filter(tags__name__in=selected_tags).distinct()

    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')

    if min_price:
        listings = listings.filter(price__gte=min_price)
    if max_price:
        listings = listings.filter(price__lte=max_price)
    listings = listings.order_by('-created_at')

    return render(request, 'home.html', {
        'listings': listings,
        'search_query': query,
    })
def listing_detail(request, listing_id):
    listing = get_object_or_404(Listing, id=listing_id)

    return render(request, 'listing_detail.html', {'listing': listing})


@login_required
def liked_items(request):
    liked_listings = request.user.liked_listings.filter(is_active=True)

    return render(request, template_name='liked.html', context={'liked_listings': liked_listings})

def chats(request):
    return render(request, 'chats.html')


def profile(request):
    return render(request, 'profile.html')


@login_required
def cabinet(request):
    active_listings = Listing.objects.filter(seller=request.user, is_active=True).order_by('-created_at').distinct()
    inactive_listings = Listing.objects.filter(seller=request.user, is_active=False).order_by('-created_at').distinct()

    my_sales = Order.objects.filter(listing__seller=request.user).order_by('-order_date')
    my_orders = Order.objects.filter(buyer=request.user).order_by('-order_date')

    return render(request, template_name='cabinet.html', context={
        'active_listings': active_listings,
        'inactive_listings': inactive_listings,
        'my_sales': my_sales,
        'my_orders': my_orders
    })

def register(request):
    if request.method == 'POST':
        form = SimpleRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('home')
    else:
        form = SimpleRegisterForm()

    return render(request, 'register.html', {'form': form})


@login_required
def edit_profile(request):
    if request.method == 'POST':
        form = EditProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            return redirect('profile')
    else:
        form = EditProfileForm(instance=request.user)

    return render(request, 'edit_profile.html', {'form': form})


@login_required
def toggle_like(request, listing_id):
    listing = get_object_or_404(Listing, id=listing_id)

    if request.user == listing.seller:
        return redirect(request.META.get('HTTP_REFERER', 'home'))

    if request.user in listing.likes.all():
        listing.likes.remove(request.user)
    else:
        listing.likes.add(request.user)

    return redirect(request.META.get('HTTP_REFERER', 'home'))

@login_required
def add_listing(request):
    if request.method == 'POST':
        form = ListingForm(request.POST, request.FILES)
        if form.is_valid():
            listing = form.save(commit=False)
            listing.seller = request.user

            listing.is_active = False

            listing.save()
            form.save_m2m()

            return redirect('listing_detail', listing_id=listing.id)
    else:
        form = ListingForm()

    return render(request, 'add_listing.html', {'form': form})

@login_required
def edit_listing(request, listing_id):
    listing = get_object_or_404(Listing, id=listing_id, seller=request.user)

    if request.method == 'POST':
        form = ListingForm(request.POST, request.FILES, instance=listing)
        if form.is_valid():
            form.save()
            return redirect('cabinet')
    else:
        form = ListingForm(instance=listing)

    return render(request, 'edit_listing.html',{'form': form, 'listing': listing})


@login_required
def publish_listing(request, listing_id):
    listing = get_object_or_404(Listing, id=listing_id, seller=request.user)

    listing.is_active = True
    listing.save()

    return redirect('listing_detail', listing_id=listing.id)


@login_required
def delete_listing(request, listing_id):
    listing = get_object_or_404(Listing, id=listing_id, seller=request.user)

    listing.delete()

    return redirect('cabinet')

@login_required
def checkout(request, listing_id):
    listing = get_object_or_404(Listing, id=listing_id, is_active=True)

    if request.user == listing.seller:
        return redirect('listing_detail', listing_id=listing.id)

    if request.method == 'POST':
        quantity = int(request.POST.get('quantity', 1))
        address = request.POST.get('shipping_address', '')

        if 0 < quantity <= listing.quantity_available:
            Order.objects.create(
                listing=listing,
                buyer=request.user,
                quantity_bought=quantity,
                total_price=listing.price * quantity,
                shipping_address=address
            )

            listing.quantity_available -= quantity
            if listing.quantity_available <= 0:
                listing.is_active = False
            listing.save()

            Notification.objects.create(
                user=listing.seller,
                message=f"💰 New Order! {request.user.username} bought {quantity}x '{listing.title}'. Ship to: {address}"
            )

            if listing.quantity_available == 0:
                scarcity_message = f"🚨 Your liked item '{listing.title}' was sold and is no longer available!"
            else:
                scarcity_message = f"🔥 Your liked item '{listing.title}' was sold! Hurry up, there are only {listing.quantity_available} of them left!"


            for liker in listing.likes.all():
                if liker != request.user:
                    Notification.objects.create(
                        user=liker,
                        message=scarcity_message
                    )
            return redirect('cabinet')

    return render(request, 'checkout.html', {'listing': listing})


def seller_profile(request, username):
    seller = get_object_or_404(User, username=username)
    seller_listings = Listing.objects.filter(seller=seller, is_active=True).order_by('-created_at')
    total_listings = seller_listings.count()

    reviews = Review.objects.filter(seller=seller).order_by('-created_at')

    avg_rating = reviews.aggregate(Avg('rating'))['rating__avg'] or 0.0
    avg_rating = round(avg_rating, 1)

    return render(request, 'seller_profile.html', {
        'seller': seller,
        'seller_listings': seller_listings,
        'total_listings': total_listings,
        'reviews': reviews,
        'avg_rating': avg_rating
    })


@login_required
def leave_review(request, order_id):
    order = get_object_or_404(Order, id=order_id, buyer=request.user)

    if hasattr(order, 'review'):
        return redirect('cabinet')

    if request.method == 'POST':
        rating = int(request.POST.get('rating', 5))
        comment = request.POST.get('comment', '')

        Review.objects.create(
            order=order,
            buyer=request.user,
            seller=order.listing.seller,
            rating=rating,
            comment=comment
        )

        order.status = 'Completed'
        order.save()

        return redirect('seller_profile', username=order.listing.seller.username)

    return render(request, 'leave_review.html', {'order': order})


@login_required
def read_notification(request, notification_id):
    notification = get_object_or_404(Notification, id=notification_id, user=request.user)
    notification.is_read = True
    notification.save()

    return redirect('/cabinet/#sales')

@login_required
def start_chat(request, username):
    seller = get_object_or_404(User, username=username)

    if request.user == seller:
        return redirect('cabinet')

    conversation = Conversation.objects.filter(participants=request.user).filter(participants=seller).first()

    if not conversation:
        conversation = Conversation.objects.create()
        conversation.participants.add(request.user, seller)

    return redirect('chat_room', conversation_id=conversation.id)


@login_required
def chat_room(request, conversation_id):
    conversation = get_object_or_404(Conversation, id=conversation_id)

    if request.user not in conversation.participants.all():
        return redirect('home')

    other_user = conversation.participants.exclude(id=request.user.id).first()

    if request.method == 'POST':
        content = request.POST.get('content')
        if content:
            Message.objects.create(
                conversation=conversation,
                sender=request.user,
                content=content
            )
            conversation.save()

            return redirect('chat_room', conversation_id=conversation.id)

    messages = conversation.messages.all()

    messages.exclude(sender=request.user).update(is_read=True)

    return render(request, 'chat_room.html', {
        'conversation': conversation,
        'messages': messages,
        'other_user': other_user
    })


@login_required
def chats(request):
    my_conversations = Conversation.objects.filter(participants=request.user).order_by('-updated_at')

    chat_list = []
    for conv in my_conversations:
        other_user = conv.participants.exclude(id=request.user.id).first()

        last_message = conv.messages.last()

        chat_list.append({
            'id': conv.id,
            'other_user': other_user,
            'last_message': last_message,
            'updated_at': conv.updated_at
        })

    return render(request, 'chats.html', {'chat_list': chat_list})