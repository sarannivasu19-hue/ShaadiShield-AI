export interface Organizer {
  id: string;
  full_name: string;
  email: string;
  organization_name: string;
  phone?: string;
  is_demo?: boolean;
  app_mode?: string;
  providers?: Record<string, string>;
}

export interface ScheduleItem {
  time: string;
  title: string;
  location: string;
}

export interface WeddingEvent {
  id: string;
  organizer_id: string;
  name: string;
  bride_name: string;
  groom_name: string;
  bride_father_name?: string | null;
  bride_mother_name?: string | null;
  groom_father_name?: string | null;
  groom_mother_name?: string | null;
  primary_wedding_person: "BRIDE" | "GROOM";
  auto_welcome_enabled: boolean;
  common_welcome_message: string;
  event_date: string;
  event_time: string;
  venue_name: string;
  venue_address: string;
  total_capacity: number;
  num_tables: number;
  seats_per_table: number;
  description: string;
  schedule: ScheduleItem[];
  qr_token: string;
  registration_url: string;
  weather_status: string;
  weather_temp_c: number | null;
  weather_updated_at: string | null;
  weather_source: string;
  is_demo: boolean;
}

export interface EventMetrics {
  total_invitations: number;
  pending_invitations?: number;
  confirmed_registrations: number;
  total_registered_attendees: number;
  checked_in_groups: number;
  total_checked_in_attendees: number;
  not_yet_arrived_attendees: number;
  available_seats: number;
  allocated_seats: number;
  occupied_seats: number;
  total_capacity: number;
  occupancy_pct: number;
  total_announcements: number;
}

export interface SeatAssignmentDetail {
  assignment_id: string;
  member_id: string;
  member_name: string;
  table_id: string;
  table_number: number;
  table_label: string;
  seat_id: string;
  seat_number: number;
  seat_label: string;
  seat_status: string;
  assigned_by: string;
}

export interface GuestSeatingSummary {
  tables: string[];
  primary_table: string;
  seat_labels: string[];
  assignments: SeatAssignmentDetail[];
}

export interface GuestRecord {
  id: string;
  event_id: string;
  full_name: string;
  mobile_number: string;
  attendee_count: number;
  family_details: string;
  preferred_language: string;
  status: string;
  is_demo: boolean;
  registered_at: string;
  seating: GuestSeatingSummary;
}

export interface SeatItem {
  id: string;
  seat_number: number;
  seat_label: string;
  status: "AVAILABLE" | "RESERVED" | "OCCUPIED";
  assignment_id: string | null;
  guest_id: string | null;
  guest_name: string | null;
  member_name: string | null;
}

export interface TableItem {
  id: string;
  table_number: number;
  table_label: string;
  capacity: number;
  allocated: number;
  available: number;
  occupancy_pct: number;
  seats: SeatItem[];
}

export interface VoiceInfo {
  id: string;
  audio_url: string;
  original_filename?: string | null;
  duration_seconds: number;
  original_language: string;
  transcription_status?: string;
  organizer_name?: string;
  transcript: string;
  is_demo_transcript: boolean;
  provider?: string;
}

export interface TranslationInfo {
  id?: string;
  target_language: string;
  translated_text: string;
  provider: string;
  is_demo_translation: boolean;
}

export interface AnnouncementItem {
  id?: string;
  announcement_id?: string;
  notification_id?: string;
  title: string;
  category: string;
  message_template?: string;
  message?: string;
  is_personalized: boolean;
  delivery_status?: string;
  status?: string;
  is_demo: boolean;
  created_at: string;
  stats?: { total: number; delivered: number; read: number; queued: number };
  voice?: VoiceInfo | null;
  translations: TranslationInfo[];
}

export interface WelcomeMessageItem {
  id: string;
  welcome_type: "PERSONALIZED" | "COMMON";
  message_text: string;
  is_read: boolean;
  delivered_at: string;
}

export interface PrivateMessageItem {
  id: string;
  conversation_id: string;
  event_id: string;
  sender_role: "GUEST" | "ORGANIZER";
  sender_id: string;
  message_text: string;
  status: "SENT" | "DELIVERED" | "READ";
  is_read_by_organizer: boolean;
  is_read_by_guest: boolean;
  created_at: string;
}

export interface OrganizerConversationSummary {
  conversation_id: string;
  event_id: string;
  event_name: string;
  guest_id: string;
  guest_name: string;
  mobile_number: string;
  table_number: string;
  seat_numbers: string[];
  latest_message: string;
  last_message_at: string;
  unread_count: number;
}

export interface ThankYouDeliveryItem {
  delivery_id: string;
  guest_id: string;
  guest_name: string;
  mobile_number: string;
  status: "SCHEDULED" | "QUEUED" | "DELIVERED" | "READ";
  delivered_at?: string | null;
  read_at?: string | null;
}

export interface ThankYouMessageItem {
  id: string;
  event_id: string;
  title: string;
  message_text: string;
  bride_name: string;
  groom_name: string;
  photo_url?: string | null;
  target_mode: "ALL" | "SELECTED";
  selected_guest_ids: string[];
  scheduled_for?: string | null;
  status: "DRAFT" | "SCHEDULED" | "SENT";
  organizer_approved: boolean;
  approved_at?: string | null;
  sent_at?: string | null;
  is_demo: boolean;
  created_at: string;
  delivery_stats: {
    total: number;
    delivered: number;
    queued: number;
    read: number;
    scheduled: number;
  };
  deliveries: ThankYouDeliveryItem[];
}

export interface GuestThankYouItem {
  delivery_id: string;
  thank_you_id: string;
  title: string;
  message: string;
  bride_name: string;
  groom_name: string;
  photo_url?: string | null;
  status: "DELIVERED" | "READ";
  sent_at: string;
  read_at?: string | null;
}

export interface WinterPlaceRecommendationItem {
  id: string;
  event_id: string;
  place_name: string;
  category: string;
  winter_experience_tag: string;
  photo_url?: string | null;
  description: string;
  full_address: string;
  google_maps_url: string;
  distance_from_venue: string;
  estimated_travel_time: string;
  suggested_visiting_time: string;
  opening_hours: string;
  transport_info: string;
  organizer_notes: string;
  organizer_approved: boolean;
  is_demo: boolean;
  created_at: string;
}
