from .models  import CustomUser
from django.contrib.auth.forms import UserCreationForm,UserChangeForm
from django.contrib.auth.forms import UserCreationForm
from .models import CustomUser

class CustomUserCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = CustomUser
        fields=('username','email','first_name','last_name','age')

class CustomUserChangeForm(UserChangeForm):
    class Meta:
        model = CustomUser
        fields=('username','email','first_name','last_name','age')
