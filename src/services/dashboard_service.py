from src.services.ad_service import get_ad_model
from src.services.booking_service import get_bookings_model
from src.services.calander_service import get_calendar_model
from src.services.goal_service import get_current_model


def get_dashboard_data(user_id):
   """ Retrieve all dashboard preview data from modules 
      Return data as dictionary"""
   dashboard_data = {
      "dash_ad" : None,
      "dash_bookings": None,
      "dash_calender" : None,
      "dash_goals" : None
   }

   try:
        dashboard_data["dash_ad"] = get_ad_model(user_id)
   except Exception as e:
      print(f"Dashboard advertising retrieval failed: {e}")

   try:
      dashboard_data["dash_bookings"] = get_bookings_model(user_id)
   except Exception as e:
      print(f"Dashboard bookings retrieval failed: {e}")

   try:
      dashboard_data["dash_calender"] = get_calendar_model(user_id)
   except Exception as e:
      print(f"Dashboard calendar retrieval failed: {e}")

   try:
      dashboard_data["dash_goals"] = get_current_model(user_id)
   except Exception as e:
      print(f"Dashboard goals retrieval failed: {e}")

   return dashboard_data


