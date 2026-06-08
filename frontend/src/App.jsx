import { useEffect, useMemo, useState } from "react";

const API_URL = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8001";

const modeLabels = {
  onsite: "Fizic",
  online: "Online",
  hybrid: "Hibrid",
};

const defaultFilters = {
  search: "",
  faculty: "",
  category: "",
  location: "",
  organizer: "",
  participation_mode: "",
  start_date: "",
  end_date: "",
  is_free_entry: "",
  requires_registration: "",
  has_qr_code: "",
  filter_logic: "and",
  sort_by: "start_at",
  sort_order: "asc",
};

const defaultFeedbackForm = {
  rating: "5",
  comment: "",
};

const defaultOrganizerEventForm = {
  title: "",
  description: "",
  start_at: "",
  end_at: "",
  faculty: "",
  category: "",
  location: "",
  participation_mode: "onsite",
  capacity: "",
  is_free_entry: true,
  registration_url: "",
  qr_code_url: "",
  sponsors: "",
  materials_url: "",
};

const defaultAdminOrganizerForm = {
  full_name: "",
  email: "",
  password: "",
  faculty: "",
  is_active: true,
};

const emptyEnrollmentSummary = {
  capacity: null,
  registered_count: 0,
  waitlisted_count: 0,
  available_slots: null,
  current_user_status: null,
};

const reminderSeverityLabels = {
  high: "urgent",
  medium: "important",
  low: "upcoming",
  info: "info",
};

const sentimentLabels = {
  positive: "Pozitiv",
  neutral: "Neutru",
  negative: "Negativ",
};

function getAuthCallbackMessage() {
  const params = new URLSearchParams(window.location.search);
  const status = params.get("status");
  const reason = params.get("reason");

  if (window.location.pathname !== "/auth/callback") {
    return null;
  }

  if (status === "success") {
    return "Autentificarea cu Google a fost finalizata cu succes.";
  }

  if (status === "error") {
    return `Autentificarea a esuat${reason ? `: ${reason}` : "."}`;
  }

  return null;
}

function formatDateRange(event) {
  const start = new Date(event.start_at);
  const end = new Date(event.end_at);
  const day = start.toLocaleDateString("ro-RO", {
    weekday: "long",
    day: "2-digit",
    month: "long",
    year: "numeric",
  });
  const times = `${start.toLocaleTimeString("ro-RO", {
    hour: "2-digit",
    minute: "2-digit",
  })} - ${end.toLocaleTimeString("ro-RO", {
    hour: "2-digit",
    minute: "2-digit",
  })}`;
  return `${day}, ${times}`;
}

function getMonthMatrix(currentMonth) {
  const firstDay = new Date(currentMonth.getFullYear(), currentMonth.getMonth(), 1);
  const lastDay = new Date(currentMonth.getFullYear(), currentMonth.getMonth() + 1, 0);
  const startOffset = (firstDay.getDay() + 6) % 7;
  const totalCells = Math.ceil((startOffset + lastDay.getDate()) / 7) * 7;
  const cells = [];

  for (let index = 0; index < totalCells; index += 1) {
    const date = new Date(firstDay);
    date.setDate(index - startOffset + 1);
    cells.push(date);
  }

  return cells;
}

function buildQuery(filters) {
  const params = new URLSearchParams();

  Object.entries(filters).forEach(([key, value]) => {
    if (value !== "") {
      params.set(key, value);
    }
  });

  return params.toString();
}

function formatReminderWindow(hoursUntilStart) {
  if (hoursUntilStart < 1) {
    return "incepe in mai putin de o ora";
  }
  if (hoursUntilStart < 24) {
    return `incepe in aproximativ ${hoursUntilStart}h`;
  }

  const days = Math.floor(hoursUntilStart / 24);
  return `incepe in aproximativ ${days} zi${days === 1 ? "" : "le"}`;
}

function getErrorMessage(detail, fallback) {
  if (typeof detail === "string" && detail.trim()) {
    return detail;
  }

  if (Array.isArray(detail)) {
    const messages = detail
      .map((item) => {
        if (typeof item === "string") {
          return item;
        }
        if (item && typeof item === "object" && "msg" in item && typeof item.msg === "string") {
          return item.msg;
        }
        return null;
      })
      .filter(Boolean);

    if (messages.length > 0) {
      return messages.join(" ");
    }
  }

  if (detail && typeof detail === "object" && "msg" in detail && typeof detail.msg === "string") {
    return detail.msg;
  }

  return fallback;
}

async function readResponseData(response) {
  const text = await response.text();
  if (!text) {
    return null;
  }

  try {
    return JSON.parse(text);
  } catch {
    return { detail: text };
  }
}

function toDateTimeLocalValue(value) {
  if (!value) {
    return "";
  }
  const date = new Date(value);
  const offset = date.getTimezoneOffset();
  const localDate = new Date(date.getTime() - offset * 60000);
  return localDate.toISOString().slice(0, 16);
}

function toOrganizerEventForm(event) {
  return {
    title: event.title ?? "",
    description: event.description ?? "",
    start_at: toDateTimeLocalValue(event.start_at),
    end_at: toDateTimeLocalValue(event.end_at),
    faculty: event.faculty ?? "",
    category: event.category ?? "",
    location: event.location ?? "",
    participation_mode: event.participation_mode ?? "onsite",
    capacity: event.capacity ?? "",
    is_free_entry: event.is_free_entry ?? true,
    registration_url: event.registration_url ?? "",
    qr_code_url: event.qr_code_url ?? "",
    sponsors: Array.isArray(event.sponsors) ? event.sponsors.join(", ") : "",
    materials_url: event.materials_url ?? "",
  };
}

function getDefaultSelectedEventId(events, currentId) {
  if (events.some((event) => event.id === currentId)) {
    return currentId;
  }

  const now = Date.now();
  const firstUpcomingEvent = events.find((event) => new Date(event.end_at).getTime() >= now);
  if (firstUpcomingEvent) {
    return firstUpcomingEvent.id;
  }

  return events.length > 0 ? events[0].id : null;
}

function EventCard({ event, active, onSelect }) {
  return (
    <button
      className={`event-card${active ? " active" : ""}`}
      onClick={() => onSelect(event)}
      type="button"
    >
      <div className="event-card-top">
        <span className="event-badge">{event.category}</span>
        <span className="event-mode">{modeLabels[event.participation_mode] ?? event.participation_mode}</span>
      </div>
      <h3>{event.title}</h3>
      <p>{formatDateRange(event)}</p>
      <p>{event.location}</p>
      <p>{event.organizer_name}</p>
    </button>
  );
}

async function openGoogleCalendar(eventId) {
  const response = await fetch(`${API_URL}/api/events/${eventId}/calendar/google`);
  if (!response.ok) {
    throw new Error("Nu am putut genera linkul pentru Google Calendar.");
  }

  const data = await response.json();
  window.open(data.url, "_blank", "noopener,noreferrer");
}

function openEventTicket(eventId) {
  window.open(`${API_URL}/api/events/${eventId}/ticket`, "_blank", "noopener,noreferrer");
}

export default function App() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState(() => getAuthCallbackMessage());
  const [authConfig, setAuthConfig] = useState({
    google_configured: false,
    google_redirect_uri: "",
    google_hosted_domain: "student.usv.ro",
  });
  const [loginForm, setLoginForm] = useState({
    email: "organizer@twaaos-sic.ro",
    password: "Organizer123!",
  });
  const [submitting, setSubmitting] = useState(false);
  const [events, setEvents] = useState([]);
  const [eventsLoading, setEventsLoading] = useState(true);
  const [eventsError, setEventsError] = useState(null);
  const [viewMode, setViewMode] = useState("list");
  const [selectedEventId, setSelectedEventId] = useState(null);
  const [currentMonth, setCurrentMonth] = useState(() => {
    const now = new Date();
    return new Date(now.getFullYear(), now.getMonth(), 1);
  });
  const [filters, setFilters] = useState(defaultFilters);
  const [feedbackEntries, setFeedbackEntries] = useState([]);
  const [feedbackLoading, setFeedbackLoading] = useState(false);
  const [feedbackSentiment, setFeedbackSentiment] = useState(null);
  const [feedbackSentimentLoading, setFeedbackSentimentLoading] = useState(false);
  const [feedbackForm, setFeedbackForm] = useState(defaultFeedbackForm);
  const [feedbackSubmitting, setFeedbackSubmitting] = useState(false);
  const [enrollmentSummary, setEnrollmentSummary] = useState(emptyEnrollmentSummary);
  const [enrollmentLoading, setEnrollmentLoading] = useState(false);
  const [enrollmentSubmitting, setEnrollmentSubmitting] = useState(false);
  const [enrollmentRefreshKey, setEnrollmentRefreshKey] = useState(0);
  const [reminders, setReminders] = useState([]);
  const [remindersLoading, setRemindersLoading] = useState(false);
  const [recommendations, setRecommendations] = useState([]);
  const [recommendationsLoading, setRecommendationsLoading] = useState(false);
  const [organizerEvents, setOrganizerEvents] = useState([]);
  const [organizerEventsLoading, setOrganizerEventsLoading] = useState(false);
  const [organizerSubmitting, setOrganizerSubmitting] = useState(false);
  const [editingOrganizerEventId, setEditingOrganizerEventId] = useState(null);
  const [organizerEventForm, setOrganizerEventForm] = useState(defaultOrganizerEventForm);
  const [selectedOrganizerEventId, setSelectedOrganizerEventId] = useState(null);
  const [participants, setParticipants] = useState([]);
  const [participantsLoading, setParticipantsLoading] = useState(false);
  const [materials, setMaterials] = useState([]);
  const [materialsLoading, setMaterialsLoading] = useState(false);
  const [selectedMaterialFile, setSelectedMaterialFile] = useState(null);
  const [organizerOverviewStats, setOrganizerOverviewStats] = useState(null);
  const [organizerOverviewLoading, setOrganizerOverviewLoading] = useState(false);
  const [selectedOrganizerStats, setSelectedOrganizerStats] = useState(null);
  const [selectedOrganizerStatsLoading, setSelectedOrganizerStatsLoading] = useState(false);
  const [adminOrganizers, setAdminOrganizers] = useState([]);
  const [adminOrganizersLoading, setAdminOrganizersLoading] = useState(false);
  const [adminOrganizerSubmitting, setAdminOrganizerSubmitting] = useState(false);
  const [editingAdminOrganizerId, setEditingAdminOrganizerId] = useState(null);
  const [adminOrganizerForm, setAdminOrganizerForm] = useState(defaultAdminOrganizerForm);
  const [adminPendingEvents, setAdminPendingEvents] = useState([]);
  const [adminPendingEventsLoading, setAdminPendingEventsLoading] = useState(false);
  const [adminPendingSubmitting, setAdminPendingSubmitting] = useState(false);
  const [adminReports, setAdminReports] = useState(null);
  const [adminReportsLoading, setAdminReportsLoading] = useState(false);
  const [adminWorkspace, setAdminWorkspace] = useState("reports");

  function handleGoogleLogin(event) {
    if (authConfig.google_configured) {
      return;
    }

    event.preventDefault();
    setMessage(
      `Google OAuth nu este configurat pe server. Adauga GOOGLE_CLIENT_ID si GOOGLE_CLIENT_SECRET in backend/.env, apoi foloseste redirect URI ${authConfig.google_redirect_uri}.`,
    );
  }

  useEffect(() => {
    async function loadProfile() {
      try {
        const configResponse = await fetch(`${API_URL}/api/auth/config`, {
          credentials: "include",
        });
        if (configResponse.ok) {
          const configData = await configResponse.json();
          setAuthConfig(configData);
        }

        const response = await fetch(`${API_URL}/api/auth/me`, {
          credentials: "include",
        });

        if (!response.ok) {
          setUser(null);
          return;
        }

        const data = await response.json();
        setUser(data);
      } catch {
        setMessage("Backend-ul nu este disponibil momentan.");
      } finally {
        setLoading(false);
      }
    }

    loadProfile();
  }, []);

  useEffect(() => {
    async function loadEvents() {
      setEventsLoading(true);
      setEventsError(null);

      try {
        const query = buildQuery(filters);
        const url = query ? `${API_URL}/api/events?${query}` : `${API_URL}/api/events`;
        const response = await fetch(url);
        if (!response.ok) {
          setEventsError("Nu am putut incarca evenimentele publice.");
          setEvents([]);
          return;
        }

        const data = await response.json();
        setEvents(data);
        setSelectedEventId((current) => getDefaultSelectedEventId(data, current));
      } catch {
        setEventsError("Lista de evenimente nu este disponibila momentan.");
        setEvents([]);
      } finally {
        setEventsLoading(false);
      }
    }

    loadEvents();
  }, [filters]);

  const selectedEvent = useMemo(
    () => events.find((event) => event.id === selectedEventId) ?? null,
    [events, selectedEventId],
  );

  useEffect(() => {
    async function loadFeedback() {
      if (!selectedEventId) {
        setFeedbackEntries([]);
        return;
      }

      setFeedbackLoading(true);
      try {
        const response = await fetch(`${API_URL}/api/events/${selectedEventId}/feedback`, {
          credentials: "include",
        });
        if (!response.ok) {
          setFeedbackEntries([]);
          return;
        }

        const data = await response.json();
        setFeedbackEntries(data);
      } catch {
        setFeedbackEntries([]);
      } finally {
        setFeedbackLoading(false);
      }
    }

    loadFeedback();
  }, [selectedEventId]);

  useEffect(() => {
    async function loadFeedbackSentiment() {
      if (!selectedEventId) {
        setFeedbackSentiment(null);
        return;
      }

      setFeedbackSentimentLoading(true);
      try {
        const response = await fetch(`${API_URL}/api/events/${selectedEventId}/feedback/sentiment`, {
          credentials: "include",
        });
        if (!response.ok) {
          setFeedbackSentiment(null);
          return;
        }

        const data = await response.json();
        setFeedbackSentiment(data);
      } catch {
        setFeedbackSentiment(null);
      } finally {
        setFeedbackSentimentLoading(false);
      }
    }

    loadFeedbackSentiment();
  }, [selectedEventId, feedbackEntries.length]);

  useEffect(() => {
    async function loadEnrollmentSummary() {
      if (!selectedEventId || !user || user.role !== "student") {
        setEnrollmentSummary(emptyEnrollmentSummary);
        return;
      }

      setEnrollmentLoading(true);
      try {
        const response = await fetch(`${API_URL}/api/events/${selectedEventId}/enrollment`, {
          credentials: "include",
        });
        if (!response.ok) {
          setEnrollmentSummary(emptyEnrollmentSummary);
          return;
        }

        const data = await response.json();
        setEnrollmentSummary(data);
      } catch {
        setEnrollmentSummary(emptyEnrollmentSummary);
      } finally {
        setEnrollmentLoading(false);
      }
    }

    loadEnrollmentSummary();
  }, [selectedEventId, user, enrollmentRefreshKey]);

  useEffect(() => {
    async function loadReminders() {
      if (!user || user.role !== "student") {
        setReminders([]);
        return;
      }

      setRemindersLoading(true);
      try {
        const response = await fetch(`${API_URL}/api/notifications/reminders`, {
          credentials: "include",
        });
        if (!response.ok) {
          setReminders([]);
          return;
        }

        const data = await response.json();
        setReminders(data);
      } catch {
        setReminders([]);
      } finally {
        setRemindersLoading(false);
      }
    }

    loadReminders();
  }, [user, enrollmentRefreshKey]);

  useEffect(() => {
    async function loadRecommendations() {
      if (!user || user.role !== "student") {
        setRecommendations([]);
        return;
      }

      setRecommendationsLoading(true);
      try {
        const response = await fetch(`${API_URL}/api/recommendations`, {
          credentials: "include",
        });
        if (!response.ok) {
          setRecommendations([]);
          return;
        }

        const data = await response.json();
        setRecommendations(data);
      } catch {
        setRecommendations([]);
      } finally {
        setRecommendationsLoading(false);
      }
    }

    loadRecommendations();
  }, [user, enrollmentRefreshKey, feedbackEntries.length]);

  useEffect(() => {
    if (!selectedEventId || !user) {
      setFeedbackForm(defaultFeedbackForm);
      return;
    }

    const myFeedback = feedbackEntries.find((entry) => entry.user_id === user.id);
    if (myFeedback) {
      setFeedbackForm({
        rating: String(myFeedback.rating),
        comment: myFeedback.comment ?? "",
      });
    } else {
      setFeedbackForm(defaultFeedbackForm);
    }
  }, [selectedEventId, feedbackEntries, user]);

  useEffect(() => {
    async function loadOrganizerEvents() {
      if (!user || !["organizer", "admin"].includes(user.role)) {
        setOrganizerEvents([]);
        return;
      }

      setOrganizerEventsLoading(true);
      try {
        const response = await fetch(`${API_URL}/api/events/mine`, {
          credentials: "include",
        });
        if (!response.ok) {
          setOrganizerEvents([]);
          return;
        }

        const data = await response.json();
        setOrganizerEvents(data);
        setSelectedOrganizerEventId((current) => {
          if (data.some((event) => event.id === current)) {
            return current;
          }
          return data.length > 0 ? data[0].id : null;
        });
      } catch {
        setOrganizerEvents([]);
      } finally {
        setOrganizerEventsLoading(false);
      }
    }

    loadOrganizerEvents();
  }, [user]);

  useEffect(() => {
    async function loadOrganizerOverview() {
      if (!user || !["organizer", "admin"].includes(user.role)) {
        setOrganizerOverviewStats(null);
        return;
      }

      setOrganizerOverviewLoading(true);
      try {
        const response = await fetch(`${API_URL}/api/events/stats/overview`, {
          credentials: "include",
        });
        if (!response.ok) {
          setOrganizerOverviewStats(null);
          return;
        }

        const data = await response.json();
        setOrganizerOverviewStats(data);
      } catch {
        setOrganizerOverviewStats(null);
      } finally {
        setOrganizerOverviewLoading(false);
      }
    }

    loadOrganizerOverview();
  }, [user]);

  useEffect(() => {
    async function loadAdminOrganizers() {
      if (!user || user.role !== "admin") {
        setAdminOrganizers([]);
        return;
      }

      setAdminOrganizersLoading(true);
      try {
        const response = await fetch(`${API_URL}/api/admin/organizers`, {
          credentials: "include",
        });
        if (!response.ok) {
          setAdminOrganizers([]);
          return;
        }

        const data = await response.json();
        setAdminOrganizers(data);
      } catch {
        setAdminOrganizers([]);
      } finally {
        setAdminOrganizersLoading(false);
      }
    }

    loadAdminOrganizers();
  }, [user]);

  useEffect(() => {
    async function loadAdminPendingEvents() {
      if (!user || user.role !== "admin") {
        setAdminPendingEvents([]);
        return;
      }

      setAdminPendingEventsLoading(true);
      try {
        const response = await fetch(`${API_URL}/api/admin/events/pending`, {
          credentials: "include",
        });
        if (!response.ok) {
          setAdminPendingEvents([]);
          return;
        }

        const data = await response.json();
        setAdminPendingEvents(data);
      } catch {
        setAdminPendingEvents([]);
      } finally {
        setAdminPendingEventsLoading(false);
      }
    }

    loadAdminPendingEvents();
  }, [user]);

  useEffect(() => {
    async function loadAdminReports() {
      if (!user || user.role !== "admin") {
        setAdminReports(null);
        return;
      }

      setAdminReportsLoading(true);
      try {
        const response = await fetch(`${API_URL}/api/admin/reports`, {
          credentials: "include",
        });
        if (!response.ok) {
          setAdminReports(null);
          return;
        }

        const data = await response.json();
        setAdminReports(data);
      } catch {
        setAdminReports(null);
      } finally {
        setAdminReportsLoading(false);
      }
    }

    loadAdminReports();
  }, [user]);

  useEffect(() => {
    async function loadParticipants() {
      if (!user || !["organizer", "admin"].includes(user.role) || !selectedOrganizerEventId) {
        setParticipants([]);
        return;
      }

      setParticipantsLoading(true);
      try {
        const response = await fetch(`${API_URL}/api/events/${selectedOrganizerEventId}/participants`, {
          credentials: "include",
        });
        if (!response.ok) {
          setParticipants([]);
          return;
        }

        const data = await response.json();
        setParticipants(data);
      } catch {
        setParticipants([]);
      } finally {
        setParticipantsLoading(false);
      }
    }

    loadParticipants();
  }, [user, selectedOrganizerEventId]);

  useEffect(() => {
    async function loadSelectedOrganizerStats() {
      if (!user || !["organizer", "admin"].includes(user.role) || !selectedOrganizerEventId) {
        setSelectedOrganizerStats(null);
        return;
      }

      setSelectedOrganizerStatsLoading(true);
      try {
        const response = await fetch(`${API_URL}/api/events/${selectedOrganizerEventId}/stats`, {
          credentials: "include",
        });
        if (!response.ok) {
          setSelectedOrganizerStats(null);
          return;
        }

        const data = await response.json();
        setSelectedOrganizerStats(data);
      } catch {
        setSelectedOrganizerStats(null);
      } finally {
        setSelectedOrganizerStatsLoading(false);
      }
    }

    loadSelectedOrganizerStats();
  }, [user, selectedOrganizerEventId]);

  useEffect(() => {
    async function loadMaterials() {
      if (!user || !["organizer", "admin"].includes(user.role) || !selectedOrganizerEventId) {
        setMaterials([]);
        return;
      }

      setMaterialsLoading(true);
      try {
        const response = await fetch(`${API_URL}/api/events/${selectedOrganizerEventId}/materials`, {
          credentials: "include",
        });
        if (!response.ok) {
          setMaterials([]);
          return;
        }

        const data = await response.json();
        setMaterials(data);
      } catch {
        setMaterials([]);
      } finally {
        setMaterialsLoading(false);
      }
    }

    loadMaterials();
  }, [user, selectedOrganizerEventId]);

  async function handleLogout() {
    await fetch(`${API_URL}/api/auth/logout`, {
      method: "POST",
      credentials: "include",
    });
    setUser(null);
    setMessage("Sesiunea a fost inchisa.");
    window.history.replaceState({}, "", "/");
  }

  async function handleLocalLogin(event) {
    event.preventDefault();
    setSubmitting(true);
    setMessage(null);

    try {
      const response = await fetch(`${API_URL}/api/auth/login`, {
        method: "POST",
        credentials: "include",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(loginForm),
      });

      const data = await readResponseData(response);
      if (!response.ok) {
        setMessage(getErrorMessage(data?.detail, "Autentificarea a esuat."));
        return;
      }

      setUser(data);
      setMessage("Autentificarea locala a fost finalizata cu succes.");
      window.history.replaceState({}, "", "/");
    } catch {
      setMessage("Nu am putut contacta backend-ul.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleFeedbackSubmit(event) {
    event.preventDefault();
    if (!selectedEvent) {
      return;
    }

    setFeedbackSubmitting(true);
    try {
      const response = await fetch(`${API_URL}/api/events/${selectedEvent.id}/feedback`, {
        method: "POST",
        credentials: "include",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          rating: Number(feedbackForm.rating),
          comment: feedbackForm.comment.trim() || null,
        }),
      });

      const data = await readResponseData(response);
      if (!response.ok) {
        setMessage(getErrorMessage(data?.detail, "Nu am putut salva feedback-ul."));
        return;
      }

      setFeedbackEntries((current) => {
        const others = current.filter((entry) => entry.user_id !== data.user_id);
        return [data, ...others];
      });
      setMessage("Feedback-ul a fost salvat.");
    } catch {
      setMessage("Nu am putut trimite feedback-ul.");
    } finally {
      setFeedbackSubmitting(false);
    }
  }

  async function handleEnrollment() {
    if (!selectedEvent) {
      return;
    }

    setEnrollmentSubmitting(true);
    try {
      const response = await fetch(`${API_URL}/api/events/${selectedEvent.id}/enroll`, {
        method: "POST",
        credentials: "include",
      });
      const data = await readResponseData(response);
      if (!response.ok) {
        setMessage(getErrorMessage(data?.detail, "Nu am putut procesa inscrierea."));
        return;
      }

      setEnrollmentRefreshKey((current) => current + 1);
      setMessage(
        data.status === "waitlisted"
          ? "Locurile sunt ocupate. Ai fost adaugat in lista de asteptare."
          : "Inscrierea la eveniment a fost efectuata cu succes.",
      );
    } catch {
      setMessage("Nu am putut contacta backend-ul pentru inscriere.");
    } finally {
      setEnrollmentSubmitting(false);
    }
  }

  async function handleEnrollmentCancel() {
    if (!selectedEvent) {
      return;
    }

    setEnrollmentSubmitting(true);
    try {
      const response = await fetch(`${API_URL}/api/events/${selectedEvent.id}/cancel`, {
        method: "POST",
        credentials: "include",
      });
      const data = await readResponseData(response);
      if (!response.ok) {
        setMessage(getErrorMessage(data?.detail, "Nu am putut anula inscrierea."));
        return;
      }

      setEnrollmentRefreshKey((current) => current + 1);
      setMessage("Inscrierea a fost anulata.");
    } catch {
      setMessage("Nu am putut contacta backend-ul pentru anularea inscrierii.");
    } finally {
      setEnrollmentSubmitting(false);
    }
  }

  async function refreshOrganizerEvents() {
    const response = await fetch(`${API_URL}/api/events/mine`, {
      credentials: "include",
    });
    if (!response.ok) {
      return;
    }

    const data = await response.json();
    setOrganizerEvents(data);
    setSelectedOrganizerEventId((current) => {
      if (data.some((event) => event.id === current)) {
        return current;
      }
      return data.length > 0 ? data[0].id : null;
    });
  }

  async function refreshOrganizerOverview() {
    const response = await fetch(`${API_URL}/api/events/stats/overview`, {
      credentials: "include",
    });
    if (!response.ok) {
      return;
    }

    const data = await response.json();
    setOrganizerOverviewStats(data);
  }

  async function refreshAdminOrganizers() {
    const response = await fetch(`${API_URL}/api/admin/organizers`, {
      credentials: "include",
    });
    if (!response.ok) {
      return;
    }

    const data = await response.json();
    setAdminOrganizers(data);
  }

  async function refreshAdminPendingEvents() {
    const response = await fetch(`${API_URL}/api/admin/events/pending`, {
      credentials: "include",
    });
    if (!response.ok) {
      return;
    }

    const data = await response.json();
    setAdminPendingEvents(data);
  }

  async function refreshAdminReports() {
    const response = await fetch(`${API_URL}/api/admin/reports`, {
      credentials: "include",
    });
    if (!response.ok) {
      return;
    }

    const data = await response.json();
    setAdminReports(data);
  }

  async function refreshSelectedOrganizerStats(eventId = selectedOrganizerEventId) {
    if (!eventId) {
      setSelectedOrganizerStats(null);
      return;
    }

    const response = await fetch(`${API_URL}/api/events/${eventId}/stats`, {
      credentials: "include",
    });
    if (!response.ok) {
      return;
    }

    const data = await response.json();
    setSelectedOrganizerStats(data);
  }

  async function refreshParticipants(eventId = selectedOrganizerEventId) {
    if (!eventId) {
      setParticipants([]);
      return;
    }
    const response = await fetch(`${API_URL}/api/events/${eventId}/participants`, {
      credentials: "include",
    });
    if (!response.ok) {
      return;
    }

    const data = await response.json();
    setParticipants(data);
  }

  async function refreshMaterials(eventId = selectedOrganizerEventId) {
    if (!eventId) {
      setMaterials([]);
      return;
    }
    const response = await fetch(`${API_URL}/api/events/${eventId}/materials`, {
      credentials: "include",
    });
    if (!response.ok) {
      return;
    }

    const data = await response.json();
    setMaterials(data);
  }

  function resetOrganizerForm() {
    setOrganizerEventForm(defaultOrganizerEventForm);
    setEditingOrganizerEventId(null);
  }

  async function handleOrganizerEventSubmit(event) {
    event.preventDefault();
    setOrganizerSubmitting(true);
    setMessage(null);

    const payload = {
      ...organizerEventForm,
      capacity: organizerEventForm.capacity === "" ? null : Number(organizerEventForm.capacity),
      registration_url: organizerEventForm.registration_url.trim() || null,
      qr_code_url: organizerEventForm.qr_code_url.trim() || null,
      sponsors: organizerEventForm.sponsors
        ? organizerEventForm.sponsors
            .split(",")
            .map((item) => item.trim())
            .filter(Boolean)
        : null,
      materials_url: organizerEventForm.materials_url.trim() || null,
    };

    try {
      const isEdit = editingOrganizerEventId !== null;
      const response = await fetch(
        isEdit ? `${API_URL}/api/events/${editingOrganizerEventId}` : `${API_URL}/api/events`,
        {
          method: isEdit ? "PUT" : "POST",
          credentials: "include",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify(payload),
        },
      );

      const data = await readResponseData(response);
      if (!response.ok) {
        setMessage(getErrorMessage(data?.detail, "Nu am putut salva evenimentul."));
        return;
      }

      await refreshOrganizerEvents();
      await refreshOrganizerOverview();
      await refreshSelectedOrganizerStats(editingOrganizerEventId ?? selectedOrganizerEventId);
      await refreshParticipants(editingOrganizerEventId ?? selectedOrganizerEventId);
      await refreshMaterials(editingOrganizerEventId ?? selectedOrganizerEventId);
      resetOrganizerForm();
      setMessage(
        isEdit
          ? "Evenimentul a fost actualizat. Daca era aprobat, a fost trimis din nou la validare."
          : "Evenimentul a fost creat cu succes.",
      );
    } catch {
      setMessage("Nu am putut contacta backend-ul pentru salvarea evenimentului.");
    } finally {
      setOrganizerSubmitting(false);
    }
  }

  function startOrganizerEdit(event) {
    setEditingOrganizerEventId(event.id);
    setOrganizerEventForm(toOrganizerEventForm(event));
  }

  async function handleOrganizerDelete(eventId) {
    setOrganizerSubmitting(true);
    setMessage(null);
    try {
      const response = await fetch(`${API_URL}/api/events/${eventId}`, {
        method: "DELETE",
        credentials: "include",
      });

      if (!response.ok) {
        const data = await readResponseData(response);
        setMessage(getErrorMessage(data?.detail, "Nu am putut sterge evenimentul."));
        return;
      }

      await refreshOrganizerEvents();
      await refreshOrganizerOverview();
      await refreshParticipants();
      await refreshMaterials();
      await refreshSelectedOrganizerStats();
      if (editingOrganizerEventId === eventId) {
        resetOrganizerForm();
      }
      setMessage("Evenimentul a fost sters.");
    } catch {
      setMessage("Nu am putut contacta backend-ul pentru stergerea evenimentului.");
    } finally {
      setOrganizerSubmitting(false);
    }
  }

  async function handleParticipantCheckIn(enrollmentId) {
    if (!selectedOrganizerEventId) {
      return;
    }

    setOrganizerSubmitting(true);
    setMessage(null);
    try {
      const response = await fetch(
        `${API_URL}/api/events/${selectedOrganizerEventId}/participants/${enrollmentId}/check-in`,
        {
          method: "POST",
          credentials: "include",
        },
      );
      const data = await readResponseData(response);
      if (!response.ok) {
        setMessage(getErrorMessage(data?.detail, "Nu am putut face check-in participantului."));
        return;
      }

      await refreshParticipants();
      await refreshOrganizerOverview();
      await refreshSelectedOrganizerStats();
      setMessage("Participantul a fost marcat ca prezent.");
    } catch {
      setMessage("Nu am putut contacta backend-ul pentru check-in.");
    } finally {
      setOrganizerSubmitting(false);
    }
  }

  async function handleMaterialUpload() {
    if (!selectedOrganizerEventId || !selectedMaterialFile) {
      return;
    }

    setOrganizerSubmitting(true);
    setMessage(null);
    try {
      const formData = new FormData();
      formData.append("file", selectedMaterialFile);

      const response = await fetch(`${API_URL}/api/events/${selectedOrganizerEventId}/materials`, {
        method: "POST",
        credentials: "include",
        body: formData,
      });
      const data = await readResponseData(response);
      if (!response.ok) {
        setMessage(getErrorMessage(data?.detail, "Nu am putut incarca materialul."));
        return;
      }

      await refreshMaterials();
      setSelectedMaterialFile(null);
      await refreshSelectedOrganizerStats();
      setMessage("Materialul a fost incarcat.");
    } catch {
      setMessage("Nu am putut contacta backend-ul pentru upload.");
    } finally {
      setOrganizerSubmitting(false);
    }
  }

  async function handleMaterialDelete(materialId) {
    if (!selectedOrganizerEventId) {
      return;
    }

    setOrganizerSubmitting(true);
    setMessage(null);
    try {
      const response = await fetch(
        `${API_URL}/api/events/${selectedOrganizerEventId}/materials/${materialId}`,
        {
          method: "DELETE",
          credentials: "include",
        },
      );
      if (!response.ok) {
        const data = await readResponseData(response);
        setMessage(getErrorMessage(data?.detail, "Nu am putut sterge materialul."));
        return;
      }

      await refreshMaterials();
      await refreshSelectedOrganizerStats();
      setMessage("Materialul a fost sters.");
    } catch {
      setMessage("Nu am putut contacta backend-ul pentru stergerea materialului.");
    } finally {
      setOrganizerSubmitting(false);
    }
  }

  function downloadMaterial(material) {
    window.open(`${API_URL}${material.download_url}`, "_blank", "noopener,noreferrer");
  }

  function exportParticipantsCsv() {
    if (!selectedOrganizerEventId) {
      return;
    }
    window.open(
      `${API_URL}/api/events/${selectedOrganizerEventId}/participants/export`,
      "_blank",
      "noopener,noreferrer",
    );
  }

  function resetAdminOrganizerForm() {
    setAdminOrganizerForm(defaultAdminOrganizerForm);
    setEditingAdminOrganizerId(null);
  }

  function startAdminOrganizerEdit(organizer) {
    setEditingAdminOrganizerId(organizer.id);
    setAdminOrganizerForm({
      full_name: organizer.full_name ?? "",
      email: organizer.email ?? "",
      password: "",
      faculty: organizer.faculty ?? "",
      is_active: organizer.is_active ?? true,
    });
  }

  async function handleAdminOrganizerSubmit(event) {
    event.preventDefault();
    setAdminOrganizerSubmitting(true);
    setMessage(null);
    try {
      const isEdit = editingAdminOrganizerId !== null;
      const normalizedFullName = adminOrganizerForm.full_name.trim();
      const normalizedEmail = adminOrganizerForm.email.trim();
      const normalizedPassword = adminOrganizerForm.password.trim();
      const normalizedFaculty = adminOrganizerForm.faculty.trim();

      if (normalizedFullName.length < 3) {
        setMessage("Numele organizerului trebuie sa aiba cel putin 3 caractere.");
        return;
      }

      if (!isEdit && normalizedEmail.length === 0) {
        setMessage("Email-ul organizerului este obligatoriu.");
        return;
      }

      if (!isEdit && normalizedPassword.length < 8) {
        setMessage("Parola organizerului trebuie sa aiba minim 8 caractere.");
        return;
      }

      if (isEdit && normalizedPassword.length > 0 && normalizedPassword.length < 8) {
        setMessage("Noua parola trebuie sa aiba minim 8 caractere.");
        return;
      }

      const payload = isEdit
        ? {
            full_name: normalizedFullName,
            faculty: normalizedFaculty || null,
            is_active: adminOrganizerForm.is_active,
            password: normalizedPassword || null,
          }
        : {
            full_name: normalizedFullName,
            email: normalizedEmail,
            password: normalizedPassword,
            faculty: normalizedFaculty || null,
          };

      const response = await fetch(
        isEdit
          ? `${API_URL}/api/admin/organizers/${editingAdminOrganizerId}`
          : `${API_URL}/api/admin/organizers`,
        {
          method: isEdit ? "PUT" : "POST",
          credentials: "include",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify(payload),
        },
      );
      const data = await readResponseData(response);
      if (!response.ok) {
        setMessage(getErrorMessage(data?.detail, "Nu am putut salva organizatorul."));
        return;
      }

      await refreshAdminOrganizers();
      await refreshAdminReports();
      resetAdminOrganizerForm();
      setMessage(isEdit ? "Organizatorul a fost actualizat." : "Organizatorul a fost creat.");
    } catch {
      setMessage("Nu am putut contacta backend-ul pentru gestionarea organizerului.");
    } finally {
      setAdminOrganizerSubmitting(false);
    }
  }

  async function handleAdminEventModeration(eventId, action) {
    setAdminPendingSubmitting(true);
    setMessage(null);
    try {
      const response = await fetch(`${API_URL}/api/admin/events/${eventId}/${action}`, {
        method: "POST",
        credentials: "include",
      });
      const data = await readResponseData(response);
      if (!response.ok) {
        setMessage(getErrorMessage(data?.detail, "Nu am putut valida evenimentul."));
        return;
      }

      await refreshAdminPendingEvents();
      await refreshOrganizerEvents();
      await refreshOrganizerOverview();
      await refreshAdminReports();
      setMessage(action === "approve" ? "Evenimentul a fost aprobat." : "Evenimentul a fost respins.");
    } catch {
      setMessage("Nu am putut contacta backend-ul pentru validarea evenimentului.");
    } finally {
      setAdminPendingSubmitting(false);
    }
  }

  const monthCells = useMemo(() => getMonthMatrix(currentMonth), [currentMonth]);
  const adminMonthlyEvents = adminReports?.monthly_events ?? [];
  const adminTopOrganizers = adminReports?.top_organizers ?? [];

  const eventsByDay = useMemo(() => {
    const mapping = new Map();
    for (const event of events) {
      const key = new Date(event.start_at).toISOString().slice(0, 10);
      const bucket = mapping.get(key) ?? [];
      bucket.push(event);
      mapping.set(key, bucket);
    }
    return mapping;
  }, [events]);

  const selectedEventEnded = selectedEvent ? new Date(selectedEvent.end_at) < new Date() : false;
  const canLeaveFeedback = Boolean(user && user.role === "student" && selectedEventEnded);
  const canEnroll = Boolean(
    user &&
      user.role === "student" &&
      selectedEvent &&
      !selectedEventEnded &&
      [null, "cancelled"].includes(enrollmentSummary.current_user_status),
  );
  const canCancelEnrollment = Boolean(
    user &&
      user.role === "student" &&
      selectedEvent &&
      !selectedEventEnded &&
      ["registered", "waitlisted"].includes(enrollmentSummary.current_user_status),
  );
  const averageRating =
    feedbackEntries.length > 0
      ? (feedbackEntries.reduce((sum, entry) => sum + entry.rating, 0) / feedbackEntries.length).toFixed(1)
      : null;
  const enrollmentButtonLabel = enrollmentSubmitting
    ? "Se proceseaza..."
    : canEnroll
      ? enrollmentSummary.current_user_status === "cancelled"
        ? "Reinscrie-ma la eveniment"
        : "Inscrie-ma la eveniment"
      : enrollmentLoading
        ? "Se verifica inscrierea..."
        : selectedEventEnded
          ? "Eveniment incheiat"
          : enrollmentSummary.current_user_status === "registered"
            ? "Esti deja inscris"
            : enrollmentSummary.current_user_status === "waitlisted"
              ? "Esti in lista de asteptare"
              : "Inscriere indisponibila";

  function changeMonth(offset) {
    setCurrentMonth((current) => new Date(current.getFullYear(), current.getMonth() + offset, 1));
  }

  function updateFilter(key, value) {
    setFilters((current) => ({
      ...current,
      [key]: value,
    }));
  }

  function resetFilters() {
    setFilters(defaultFilters);
  }

  function downloadIcs(eventId) {
    window.open(`${API_URL}/api/events/${eventId}/calendar.ics`, "_blank", "noopener,noreferrer");
  }

  return (
    <main className="page-shell">
      <section className="hero-card">
        <div className="section-header">
          <div>
            <p className="eyebrow">USV Event Hub</p>
            <h1>TWAAOS-SIC</h1>
            <p className="lead">
              Studentii pot cauta si filtra evenimentele publice dupa criteriile cerute in caietul
              de sarcini, apoi le pot explora in lista sau calendar.
            </p>
          </div>

          {loading ? (
            <p className="profile-pill">Se verifica sesiunea...</p>
          ) : user ? (
            <div className="profile-pill">
              <strong>{user.full_name}</strong>
              <span>{user.role}</span>
              <button className="tiny-button" onClick={handleLogout} type="button">
                Logout
              </button>
            </div>
          ) : null}
        </div>

        <div className="auth-grid">
          <div className="api-box">
            <p className="auth-kicker">Acces student</p>
            <h2>Intra rapid cu contul institutional</h2>
            <p className="auth-copy">
              Autentificarea studentilor se face exclusiv prin Google, folosind domeniul
              institutional `student.usv.ro`.
            </p>
            <a
              className={`primary-button google-button${authConfig.google_configured ? "" : " disabled-link"}`}
              href={`${API_URL}/api/auth/google/login`}
              onClick={handleGoogleLogin}
              aria-disabled={!authConfig.google_configured}
            >
              <span className="google-mark">G</span>
              Continua cu Google
            </a>
            {!authConfig.google_configured ? (
              <div className="oauth-help">
                <p>Google OAuth nu este configurat inca pe server.</p>
                <p>{`Redirect URI necesar: ${authConfig.google_redirect_uri || "n/a"}`}</p>
                <p>{`Domeniu permis: ${authConfig.google_hosted_domain}`}</p>
              </div>
            ) : null}
          </div>

          <form className="local-auth-card" onSubmit={handleLocalLogin}>
            <p className="auth-kicker">Acces administrativ</p>
            <h2>Organizer / Admin</h2>
            <p className="auth-copy auth-copy-dark">
              Organizatorii si administratorii folosesc autentificare locala cu email si parola.
            </p>
            <label>
              Email
              <input
                type="email"
                value={loginForm.email}
                onChange={(event) =>
                  setLoginForm((current) => ({
                    ...current,
                    email: event.target.value,
                  }))
                }
              />
            </label>
            <label>
              Parola
              <input
                type="password"
                value={loginForm.password}
                onChange={(event) =>
                  setLoginForm((current) => ({
                    ...current,
                    password: event.target.value,
                  }))
                }
              />
            </label>
            <button className="primary-button secondary" disabled={submitting} type="submit">
              {submitting ? "Se autentifica..." : "Login local"}
            </button>
          </form>
        </div>

        {message ? <p className="status-banner">{message}</p> : null}

        {user?.role === "organizer" ? (
          <section className="student-shell">
            <div className="student-topbar">
              <div>
                <p className="eyebrow">Workspace organizer</p>
                <h2>Gestioneaza evenimentele fara sa te pierzi in ecrane</h2>
                <p className="section-copy">
                  Creeaza sau editeaza evenimentele, apoi lucreaza pe rand cu participantii,
                  materialele si statisticile pentru evenimentul selectat.
                </p>
              </div>
            </div>

            <div className="student-grid">
              <div className="student-left">
                <section className="filters-card">
                  <div className="filters-header">
                    <div>
                      <p className="eyebrow">Rezumat rapid</p>
                      <h3>Overview pentru contul tau</h3>
                    </div>
                  </div>
                  {organizerOverviewLoading ? (
                    <p className="empty-state">Se calculeaza statisticile generale...</p>
                  ) : !organizerOverviewStats ? (
                    <p className="empty-state">Statisticile nu sunt disponibile momentan.</p>
                  ) : (
                    <div className="enrollment-stats">
                      <p>{`Total evenimente: ${organizerOverviewStats.total_events}`}</p>
                      <p>{`Evenimente aprobate: ${organizerOverviewStats.approved_events}`}</p>
                      <p>{`Evenimente in asteptare: ${organizerOverviewStats.pending_events}`}</p>
                      <p>{`Participanti confirmati: ${organizerOverviewStats.total_registered_participants}`}</p>
                      <p>{`Feedback-uri totale: ${organizerOverviewStats.total_feedback_entries}`}</p>
                    </div>
                  )}
                </section>

                <section className="filters-card">
                  <div className="filters-header">
                    <div>
                      <p className="eyebrow">Evenimentele mele</p>
                      <h3>Alege evenimentul cu care lucrezi</h3>
                    </div>
                  </div>
                  {organizerEventsLoading ? (
                    <p className="empty-state">Se incarca evenimentele gestionate...</p>
                  ) : organizerEvents.length === 0 ? (
                    <p className="empty-state">Nu exista inca evenimente create de acest organizator.</p>
                  ) : (
                    <div className="events-stack">
                      {organizerEvents.map((event) => (
                        <article className="event-card" key={`organizer-${event.id}`}>
                          <div className="event-card-top">
                            <span className="event-badge">{event.category}</span>
                            <span className="event-mode">{event.status}</span>
                          </div>
                          <h3>{event.title}</h3>
                          <p>{formatDateRange(event)}</p>
                          <p>{event.location}</p>
                          <div className="calendar-actions">
                            <button
                              className="primary-button secondary"
                              onClick={() => setSelectedOrganizerEventId(event.id)}
                              type="button"
                            >
                              Participanti
                            </button>
                            <button
                              className="primary-button secondary"
                              onClick={() => startOrganizerEdit(event)}
                              type="button"
                            >
                              Editeaza
                            </button>
                            <button
                              className="primary-button secondary"
                              disabled={organizerSubmitting}
                              onClick={() => handleOrganizerDelete(event.id)}
                              type="button"
                            >
                              Sterge
                            </button>
                          </div>
                        </article>
                      ))}
                    </div>
                  )}
                </section>
              </div>

              <aside className="event-detail-card">
                <div className="feedback-header">
                  <div>
                    <p className="eyebrow">Formular organizator</p>
                    <h3>{editingOrganizerEventId ? "Editeaza eveniment" : "Creeaza eveniment"}</h3>
                    <p className="form-copy">
                      Completeaza mai intai informatiile esentiale. Dupa salvare poti continua cu
                      participanti, materiale si statistici.
                    </p>
                  </div>
                </div>

                <form className="feedback-form" onSubmit={handleOrganizerEventSubmit}>
                  <div className="form-grid">
                    <label>
                      Titlu
                      <input
                        placeholder="Ex: Hackathon civic USV"
                        type="text"
                        value={organizerEventForm.title}
                        onChange={(event) =>
                          setOrganizerEventForm((current) => ({ ...current, title: event.target.value }))
                        }
                      />
                    </label>
                    <label>
                      Facultate
                      <input
                        placeholder="Ex: FIESC"
                        type="text"
                        value={organizerEventForm.faculty}
                        onChange={(event) =>
                          setOrganizerEventForm((current) => ({ ...current, faculty: event.target.value }))
                        }
                      />
                    </label>
                    <label className="form-field-full">
                      Descriere
                      <textarea
                        rows="4"
                        placeholder="Spune pe scurt ce se intampla, cui se adreseaza si ce castiga participantii."
                        value={organizerEventForm.description}
                        onChange={(event) =>
                          setOrganizerEventForm((current) => ({
                            ...current,
                            description: event.target.value,
                          }))
                        }
                      />
                    </label>
                    <label>
                      Start
                      <input
                        type="datetime-local"
                        value={organizerEventForm.start_at}
                        onChange={(event) =>
                          setOrganizerEventForm((current) => ({ ...current, start_at: event.target.value }))
                        }
                      />
                    </label>
                    <label>
                      Sfarsit
                      <input
                        type="datetime-local"
                        value={organizerEventForm.end_at}
                        onChange={(event) =>
                          setOrganizerEventForm((current) => ({ ...current, end_at: event.target.value }))
                        }
                      />
                    </label>
                    <label>
                      Categorie
                      <input
                        placeholder="Ex: workshop, hackathon, cariera"
                        type="text"
                        value={organizerEventForm.category}
                        onChange={(event) =>
                          setOrganizerEventForm((current) => ({ ...current, category: event.target.value }))
                        }
                      />
                    </label>
                    <label>
                      Locatie
                      <input
                        placeholder="Ex: Corp E, sala 205"
                        type="text"
                        value={organizerEventForm.location}
                        onChange={(event) =>
                          setOrganizerEventForm((current) => ({ ...current, location: event.target.value }))
                        }
                      />
                    </label>
                    <label>
                      Modalitate participare
                      <select
                        value={organizerEventForm.participation_mode}
                        onChange={(event) =>
                          setOrganizerEventForm((current) => ({
                            ...current,
                            participation_mode: event.target.value,
                          }))
                        }
                      >
                        <option value="onsite">Fizic</option>
                        <option value="online">Online</option>
                        <option value="hybrid">Hibrid</option>
                      </select>
                    </label>
                    <label>
                      Capacitate
                      <input
                        min="1"
                        placeholder="Ex: 120"
                        type="number"
                        value={organizerEventForm.capacity}
                        onChange={(event) =>
                          setOrganizerEventForm((current) => ({ ...current, capacity: event.target.value }))
                        }
                      />
                    </label>
                    <label>
                      Intrare libera
                      <select
                        value={organizerEventForm.is_free_entry ? "true" : "false"}
                        onChange={(event) =>
                          setOrganizerEventForm((current) => ({
                            ...current,
                            is_free_entry: event.target.value === "true",
                          }))
                        }
                      >
                        <option value="true">Da</option>
                        <option value="false">Nu</option>
                      </select>
                    </label>
                    <label>
                      Link inscriere
                      <input
                        placeholder="https://..."
                        type="url"
                        value={organizerEventForm.registration_url}
                        onChange={(event) =>
                          setOrganizerEventForm((current) => ({
                            ...current,
                            registration_url: event.target.value,
                          }))
                        }
                      />
                    </label>
                    <label>
                      Cod QR
                      <input
                        placeholder="https://..."
                        type="url"
                        value={organizerEventForm.qr_code_url}
                        onChange={(event) =>
                          setOrganizerEventForm((current) => ({ ...current, qr_code_url: event.target.value }))
                        }
                      />
                    </label>
                    <label className="form-field-full">
                      Sponsori
                      <input
                        type="text"
                        placeholder="USV, Sponsor 2"
                        value={organizerEventForm.sponsors}
                        onChange={(event) =>
                          setOrganizerEventForm((current) => ({ ...current, sponsors: event.target.value }))
                        }
                      />
                    </label>
                    <label className="form-field-full">
                      Materiale externe
                      <input
                        placeholder="https://..."
                        type="url"
                        value={organizerEventForm.materials_url}
                        onChange={(event) =>
                          setOrganizerEventForm((current) => ({
                            ...current,
                            materials_url: event.target.value,
                          }))
                        }
                      />
                    </label>
                  </div>
                  <div className="calendar-actions">
                    <button className="primary-button" disabled={organizerSubmitting} type="submit">
                      {organizerSubmitting
                        ? "Se salveaza..."
                        : editingOrganizerEventId
                          ? "Actualizeaza evenimentul"
                          : "Creeaza evenimentul"}
                    </button>
                    <button
                      className="primary-button secondary"
                      onClick={resetOrganizerForm}
                      type="button"
                    >
                      Reseteaza formularul
                    </button>
                  </div>
                </form>

                <section className="enrollment-card">
                  <div className="feedback-header">
                    <div>
                      <p className="eyebrow">Organizator / Punctul B5</p>
                      <h3>Statistici pentru evenimentul selectat</h3>
                    </div>
                  </div>

                  {selectedOrganizerStatsLoading ? (
                    <p className="feedback-note">Se calculeaza statisticile evenimentului...</p>
                  ) : !selectedOrganizerStats ? (
                    <p className="feedback-note">Selecteaza un eveniment pentru a vedea statisticile.</p>
                  ) : (
                    <>
                      <div className="enrollment-stats">
                        <p>{`Participanti confirmati: ${selectedOrganizerStats.registered_count}`}</p>
                        <p>{`Participanti prezenti: ${selectedOrganizerStats.attended_count}`}</p>
                        <p>{`Lista de asteptare: ${selectedOrganizerStats.waitlisted_count}`}</p>
                        <p>{`Inscrieri anulate: ${selectedOrganizerStats.cancelled_count}`}</p>
                        <p>
                          {selectedOrganizerStats.capacity === null
                            ? "Capacitate nelimitata"
                            : `Rata ocupare: ${selectedOrganizerStats.occupancy_rate ?? 0}%`}
                        </p>
                        <p>{`Feedback-uri: ${selectedOrganizerStats.feedback_count}`}</p>
                        <p>
                          {selectedOrganizerStats.average_rating === null
                            ? "Rating mediu indisponibil"
                            : `Rating mediu: ${selectedOrganizerStats.average_rating}/5`}
                        </p>
                        <p>{`Materiale publicate: ${selectedOrganizerStats.material_count}`}</p>
                      </div>
                      <div className="sentiment-summary">
                        <span className="sentiment-pill negative">{`1★: ${selectedOrganizerStats.rating_breakdown.one_star}`}</span>
                        <span className="sentiment-pill negative">{`2★: ${selectedOrganizerStats.rating_breakdown.two_star}`}</span>
                        <span className="sentiment-pill neutral">{`3★: ${selectedOrganizerStats.rating_breakdown.three_star}`}</span>
                        <span className="sentiment-pill positive">{`4★: ${selectedOrganizerStats.rating_breakdown.four_star}`}</span>
                        <span className="sentiment-pill positive">{`5★: ${selectedOrganizerStats.rating_breakdown.five_star}`}</span>
                      </div>
                    </>
                  )}
                </section>

                <section className="enrollment-card">
                  <div className="feedback-header">
                    <div>
                      <p className="eyebrow">Organizator / Punctul B3</p>
                      <h3>Managementul participantilor</h3>
                    </div>
                  </div>

                  <div className="calendar-actions">
                    <button
                      className="primary-button secondary"
                      disabled={!selectedOrganizerEventId}
                      onClick={exportParticipantsCsv}
                      type="button"
                    >
                      Export CSV
                    </button>
                  </div>

                  {participantsLoading ? (
                    <p className="feedback-note">Se incarca participantii...</p>
                  ) : participants.length === 0 ? (
                    <p className="feedback-note">Nu exista participanti pentru evenimentul selectat.</p>
                  ) : (
                    <div className="feedback-list">
                      {participants.map((participant) => (
                        <article className="feedback-item" key={`participant-${participant.id}`}>
                          <div className="feedback-item-top">
                            <strong>{participant.user_name}</strong>
                            <span>{participant.status}</span>
                          </div>
                          <p>{participant.user_email}</p>
                          <p>{`Inscris la: ${new Date(participant.registered_at).toLocaleString("ro-RO")}`}</p>
                          <div className="calendar-actions">
                            <button
                              className="primary-button secondary"
                              disabled={
                                organizerSubmitting ||
                                !["registered", "attended"].includes(participant.status)
                              }
                              onClick={() => handleParticipantCheckIn(participant.id)}
                              type="button"
                            >
                              {participant.status === "attended" ? "Check-in facut" : "Check-in"}
                            </button>
                          </div>
                        </article>
                      ))}
                    </div>
                  )}
                </section>

                <section className="enrollment-card">
                  <div className="feedback-header">
                    <div>
                      <p className="eyebrow">Organizator / Punctul B4</p>
                      <h3>Materiale eveniment</h3>
                    </div>
                  </div>

                  <div className="calendar-actions">
                    <input
                      type="file"
                      onChange={(event) => setSelectedMaterialFile(event.target.files?.[0] ?? null)}
                    />
                    <button
                      className="primary-button secondary"
                      disabled={!selectedOrganizerEventId || !selectedMaterialFile || organizerSubmitting}
                      onClick={handleMaterialUpload}
                      type="button"
                    >
                      Incarca material
                    </button>
                  </div>

                  {materialsLoading ? (
                    <p className="feedback-note">Se incarca materialele...</p>
                  ) : materials.length === 0 ? (
                    <p className="feedback-note">Nu exista materiale publicate pentru evenimentul selectat.</p>
                  ) : (
                    <div className="feedback-list">
                      {materials.map((material) => (
                        <article className="feedback-item" key={`material-${material.id}`}>
                          <div className="feedback-item-top">
                            <strong>{material.file_name}</strong>
                            <span>{`${Math.round(material.file_size / 1024)} KB`}</span>
                          </div>
                          <p>{material.content_type || "tip necunoscut"}</p>
                          <div className="calendar-actions">
                            <button
                              className="primary-button secondary"
                              onClick={() => downloadMaterial(material)}
                              type="button"
                            >
                              Descarca
                            </button>
                            <button
                              className="primary-button secondary"
                              disabled={organizerSubmitting}
                              onClick={() => handleMaterialDelete(material.id)}
                              type="button"
                            >
                              Sterge
                            </button>
                          </div>
                        </article>
                      ))}
                    </div>
                  )}
                </section>
              </aside>
            </div>
          </section>
        ) : null}

        {user?.role === "admin" ? (
          <section className="student-shell">
            <div className="student-topbar">
              <div>
                <p className="eyebrow">Console admin</p>
                <h2>Validare, conturi si rapoarte intr-un flux mai clar</h2>
                <p className="section-copy">
                  Foloseste tab-urile de mai jos. Asa eviti sa intri din greseala in fluxuri de
                  organizer si ramane clar ce ai de facut.
                </p>
              </div>
            </div>

            <div className="dashboard-tabs">
              <button
                className={`dashboard-tab${adminWorkspace === "reports" ? " active" : ""}`}
                onClick={() => setAdminWorkspace("reports")}
                type="button"
              >
                Rapoarte
              </button>
              <button
                className={`dashboard-tab${adminWorkspace === "pending" ? " active" : ""}`}
                onClick={() => setAdminWorkspace("pending")}
                type="button"
              >
                Validare evenimente
              </button>
              <button
                className={`dashboard-tab${adminWorkspace === "organizers" ? " active" : ""}`}
                onClick={() => setAdminWorkspace("organizers")}
                type="button"
              >
                Conturi organizer
              </button>
            </div>

            {adminWorkspace === "reports" ? (
              <section className="filters-card workspace-panel">
                <div className="filters-header">
                  <div>
                    <p className="eyebrow">Administrator / C4</p>
                    <h3>Rapoarte generale</h3>
                  </div>
                </div>
                {adminReportsLoading ? (
                  <p className="empty-state">Se genereaza rapoartele administrative...</p>
                ) : !adminReports ? (
                  <p className="empty-state">Rapoartele nu sunt disponibile momentan.</p>
                ) : (
                  <>
                    <div className="summary-grid">
                      <article className="summary-card">
                        <span>Total evenimente</span>
                        <strong>{adminReports.total_events}</strong>
                      </article>
                      <article className="summary-card">
                        <span>Aprobate</span>
                        <strong>{adminReports.approved_events}</strong>
                      </article>
                      <article className="summary-card">
                        <span>Pending</span>
                        <strong>{adminReports.pending_events}</strong>
                      </article>
                      <article className="summary-card">
                        <span>Respinse</span>
                        <strong>{adminReports.rejected_events}</strong>
                      </article>
                      <article className="summary-card">
                        <span>Participare medie</span>
                        <strong>{adminReports.average_participation_per_event}</strong>
                      </article>
                    </div>

                    <div className="workspace-columns">
                      <section className="workspace-subcard">
                        <div className="feedback-header">
                          <div>
                            <p className="eyebrow">Calendar administrativ</p>
                            <h3>Evenimente pe luna</h3>
                          </div>
                        </div>
                        <div className="feedback-list">
                          {adminMonthlyEvents.length === 0 ? (
                            <p className="feedback-note">Nu exista inca evenimente raportate.</p>
                          ) : (
                            adminMonthlyEvents.map((item) => (
                              <article className="feedback-item" key={`month-${item.month}`}>
                                <div className="feedback-item-top">
                                  <strong>{item.month}</strong>
                                  <span>{`${item.events_count} evenimente`}</span>
                                </div>
                              </article>
                            ))
                          )}
                        </div>
                      </section>

                      <section className="workspace-subcard">
                        <div className="feedback-header">
                          <div>
                            <p className="eyebrow">Performanta conturi</p>
                            <h3>Top organizatori</h3>
                          </div>
                        </div>
                        <div className="feedback-list">
                          {adminTopOrganizers.length === 0 ? (
                            <p className="feedback-note">Nu exista suficienta activitate pentru clasament.</p>
                          ) : (
                            adminTopOrganizers.map((item) => (
                              <article className="feedback-item" key={`organizer-report-${item.organizer_id}`}>
                                <div className="feedback-item-top">
                                  <strong>{item.organizer_name}</strong>
                                  <span>{`${item.events_count} evenimente`}</span>
                                </div>
                              </article>
                            ))
                          )}
                        </div>
                      </section>
                    </div>
                  </>
                )}
              </section>
            ) : null}

            {adminWorkspace === "pending" ? (
              <section className="filters-card workspace-panel">
                <div className="filters-header">
                  <div>
                    <p className="eyebrow">Administrator / C3</p>
                    <h3>Validare inainte de publicare</h3>
                  </div>
                </div>
                {adminPendingEventsLoading ? (
                  <p className="empty-state">Se incarca evenimentele in asteptare...</p>
                ) : adminPendingEvents.length === 0 ? (
                  <p className="empty-state">Nu exista evenimente care asteapta validare.</p>
                ) : (
                  <div className="events-stack">
                    {adminPendingEvents.map((pendingEvent) => (
                      <article className="event-card" key={`pending-${pendingEvent.id}`}>
                        <div className="event-card-top">
                          <span className="event-badge">{pendingEvent.category}</span>
                          <span className="event-mode">{pendingEvent.organizer_name}</span>
                        </div>
                        <h3>{pendingEvent.title}</h3>
                        <p>{formatDateRange(pendingEvent)}</p>
                        <p>{pendingEvent.location}</p>
                        <div className="calendar-actions">
                          <button
                            className="primary-button"
                            disabled={adminPendingSubmitting}
                            onClick={() => handleAdminEventModeration(pendingEvent.id, "approve")}
                            type="button"
                          >
                            Aproba
                          </button>
                          <button
                            className="primary-button secondary"
                            disabled={adminPendingSubmitting}
                            onClick={() => handleAdminEventModeration(pendingEvent.id, "reject")}
                            type="button"
                          >
                            Respinge
                          </button>
                        </div>
                      </article>
                    ))}
                  </div>
                )}
              </section>
            ) : null}

            {adminWorkspace === "organizers" ? (
              <div className="student-grid">
                <div className="student-left">
                  <section className="filters-card workspace-panel">
                    <div className="filters-header">
                      <div>
                        <p className="eyebrow">Administrator / C2</p>
                        <h3>Lista organizeri</h3>
                      </div>
                    </div>
                    {adminOrganizersLoading ? (
                      <p className="empty-state">Se incarca organizerii...</p>
                    ) : adminOrganizers.length === 0 ? (
                      <p className="empty-state">Nu exista organizeri inregistrati.</p>
                    ) : (
                      <div className="events-stack">
                        {adminOrganizers.map((organizer) => (
                          <article className="event-card" key={`admin-organizer-${organizer.id}`}>
                            <div className="event-card-top">
                              <span className="event-badge">{organizer.is_active ? "activ" : "inactiv"}</span>
                              <span className="event-mode">{organizer.faculty || "fara facultate"}</span>
                            </div>
                            <h3>{organizer.full_name}</h3>
                            <p>{organizer.email}</p>
                            <div className="calendar-actions">
                              <button
                                className="primary-button secondary"
                                onClick={() => startAdminOrganizerEdit(organizer)}
                                type="button"
                              >
                                Editeaza contul
                              </button>
                            </div>
                          </article>
                        ))}
                      </div>
                    )}
                  </section>
                </div>

                <aside className="event-detail-card">
                  <div className="feedback-header">
                    <div>
                      <p className="eyebrow">Formular admin</p>
                      <h3>{editingAdminOrganizerId ? "Actualizeaza organizer" : "Creeaza organizer"}</h3>
                      <p className="form-copy">
                        Creeaza contul, apoi foloseste editarea doar pentru corectii, schimbare de
                        parola sau activare/dezactivare.
                      </p>
                    </div>
                  </div>
                  <form className="feedback-form" onSubmit={handleAdminOrganizerSubmit}>
                    <div className="form-grid">
                      <label>
                        Nume complet
                        <input
                          placeholder="Ex: Andrei Popescu"
                          type="text"
                          value={adminOrganizerForm.full_name}
                          onChange={(event) =>
                            setAdminOrganizerForm((current) => ({ ...current, full_name: event.target.value }))
                          }
                        />
                      </label>
                      <label>
                        Facultate
                        <input
                          placeholder="Ex: FIESC"
                          type="text"
                          value={adminOrganizerForm.faculty}
                          onChange={(event) =>
                            setAdminOrganizerForm((current) => ({ ...current, faculty: event.target.value }))
                          }
                        />
                      </label>
                      <label>
                        Email
                        <input
                          disabled={editingAdminOrganizerId !== null}
                          placeholder="organizer@twaaos-sic.ro"
                          type="email"
                          value={adminOrganizerForm.email}
                          onChange={(event) =>
                            setAdminOrganizerForm((current) => ({ ...current, email: event.target.value }))
                          }
                        />
                      </label>
                      <label>
                        Parola {editingAdminOrganizerId ? "(optional la editare)" : ""}
                        <input
                          placeholder={editingAdminOrganizerId ? "Lasa gol daca nu schimbi parola" : "Minim 8 caractere"}
                          type="password"
                          value={adminOrganizerForm.password}
                          onChange={(event) =>
                            setAdminOrganizerForm((current) => ({ ...current, password: event.target.value }))
                          }
                        />
                      </label>
                      {editingAdminOrganizerId !== null ? (
                        <label className="form-field-full">
                          Stare cont
                          <select
                            value={adminOrganizerForm.is_active ? "true" : "false"}
                            onChange={(event) =>
                              setAdminOrganizerForm((current) => ({
                                ...current,
                                is_active: event.target.value === "true",
                              }))
                            }
                          >
                            <option value="true">Activ</option>
                            <option value="false">Inactiv</option>
                          </select>
                        </label>
                      ) : null}
                    </div>
                    <div className="calendar-actions">
                      <button className="primary-button" disabled={adminOrganizerSubmitting} type="submit">
                        {adminOrganizerSubmitting
                          ? "Se salveaza..."
                          : editingAdminOrganizerId
                            ? "Actualizeaza organizer"
                            : "Creeaza organizer"}
                      </button>
                      <button
                        className="primary-button secondary"
                        onClick={resetAdminOrganizerForm}
                        type="button"
                      >
                        Reseteaza formularul
                      </button>
                    </div>
                  </form>
                </aside>
              </div>
            ) : null}
          </section>
        ) : null}

        {user?.role === "student" ? (
          <section className="filters-card">
            <div className="filters-header">
              <div>
                <p className="eyebrow">Student / Punctul 10</p>
                <h3>Notificari si remindere</h3>
              </div>
            </div>

            {remindersLoading ? (
              <p className="empty-state">Se incarca reminderele tale...</p>
            ) : reminders.length === 0 ? (
              <p className="empty-state">
                Nu ai remindere active. Inscrie-te la un eveniment viitor pentru a primi notificari in aplicatie.
              </p>
            ) : (
              <div className="events-stack">
                {reminders.map((reminder) => (
                  <button
                    key={`${reminder.event_id}-${reminder.reminder_type}`}
                    className={`event-card reminder-card ${reminderSeverityLabels[reminder.severity] ?? "info"}`}
                    onClick={() => setSelectedEventId(reminder.event_id)}
                    type="button"
                  >
                    <div className="event-card-top">
                      <span className="event-badge">{reminder.enrollment_status}</span>
                      <span className="event-mode">{formatReminderWindow(reminder.hours_until_start)}</span>
                    </div>
                    <h3>{reminder.event_title}</h3>
                    <p>{reminder.message}</p>
                    <p>{formatDateRange({ start_at: reminder.event_start_at, end_at: reminder.event_end_at })}</p>
                    <p>{reminder.location}</p>
                  </button>
                ))}
              </div>
            )}
          </section>
        ) : null}

        {user?.role === "student" ? (
          <section className="filters-card">
            <div className="filters-header">
              <div>
                <p className="eyebrow">Student / Punctul 12</p>
                <h3>Recomandari personalizate</h3>
              </div>
            </div>

            {recommendationsLoading ? (
              <p className="empty-state">Se calculeaza recomandarile personalizate...</p>
            ) : recommendations.length === 0 ? (
              <p className="empty-state">
                Nu exista inca recomandari personalizate. Exploreaza, inscrie-te si ofera feedback pentru a-ti construi profilul de interes.
              </p>
            ) : (
              <div className="events-stack">
                {recommendations.map((item) => (
                  <button
                    key={`recommendation-${item.event.id}`}
                    className="event-card"
                    onClick={() => setSelectedEventId(item.event.id)}
                    type="button"
                  >
                    <div className="event-card-top">
                      <span className="event-badge">{item.event.category}</span>
                      <span className="event-mode">{`Scor ${item.score}`}</span>
                    </div>
                    <h3>{item.event.title}</h3>
                    <p>{formatDateRange(item.event)}</p>
                    <p>{item.event.location}</p>
                    <p>{`Motiv: ${item.reason}`}</p>
                  </button>
                ))}
              </div>
            )}
          </section>
        ) : null}

        <section className="student-shell">
          <div className="student-topbar">
            <div>
              <p className="eyebrow">Student / Flux principal</p>
              <h2>Descopera si gestioneaza participarea la evenimente</h2>
            </div>

            <div className="segmented">
              <button
                className={viewMode === "list" ? "active" : ""}
                onClick={() => setViewMode("list")}
                type="button"
              >
                Lista
              </button>
              <button
                className={viewMode === "calendar" ? "active" : ""}
                onClick={() => setViewMode("calendar")}
                type="button"
              >
                Calendar
              </button>
            </div>
          </div>

          <section className="filters-card">
            <div className="filters-header">
              <div>
                <p className="eyebrow">Criterii de filtrare</p>
                <h3>Gaseste rapid evenimentul potrivit</h3>
              </div>
              <button className="reset-button" onClick={resetFilters} type="button">
                Reseteaza filtrele
              </button>
            </div>

            <div className="filters-grid">
              <label>
                Cautare
                <input
                  type="text"
                  placeholder="titlu, descriere, organizator..."
                  value={filters.search}
                  onChange={(event) => updateFilter("search", event.target.value)}
                />
              </label>
              <label>
                Facultate / departament
                <input
                  type="text"
                  value={filters.faculty}
                  onChange={(event) => updateFilter("faculty", event.target.value)}
                />
              </label>
              <label>
                Categorie
                <input
                  type="text"
                  value={filters.category}
                  onChange={(event) => updateFilter("category", event.target.value)}
                />
              </label>
              <label>
                Locatie
                <input
                  type="text"
                  value={filters.location}
                  onChange={(event) => updateFilter("location", event.target.value)}
                />
              </label>
              <label>
                Organizator
                <input
                  type="text"
                  value={filters.organizer}
                  onChange={(event) => updateFilter("organizer", event.target.value)}
                />
              </label>
              <label>
                Modalitate participare
                <select
                  value={filters.participation_mode}
                  onChange={(event) => updateFilter("participation_mode", event.target.value)}
                >
                  <option value="">Toate</option>
                  <option value="onsite">Fizic</option>
                  <option value="online">Online</option>
                  <option value="hybrid">Hibrid</option>
                </select>
              </label>
              <label>
                Data start de la
                <input
                  type="datetime-local"
                  value={filters.start_date}
                  onChange={(event) => updateFilter("start_date", event.target.value)}
                />
              </label>
              <label>
                Data pana la
                <input
                  type="datetime-local"
                  value={filters.end_date}
                  onChange={(event) => updateFilter("end_date", event.target.value)}
                />
              </label>
              <label>
                Intrare
                <select
                  value={filters.is_free_entry}
                  onChange={(event) => updateFilter("is_free_entry", event.target.value)}
                >
                  <option value="">Oricare</option>
                  <option value="true">Intrare libera</option>
                  <option value="false">Cu acces restrictionat</option>
                </select>
              </label>
              <label>
                Necesita inscriere
                <select
                  value={filters.requires_registration}
                  onChange={(event) => updateFilter("requires_registration", event.target.value)}
                >
                  <option value="">Oricare</option>
                  <option value="true">Da</option>
                  <option value="false">Nu</option>
                </select>
              </label>
              <label>
                Are cod QR
                <select
                  value={filters.has_qr_code}
                  onChange={(event) => updateFilter("has_qr_code", event.target.value)}
                >
                  <option value="">Oricare</option>
                  <option value="true">Da</option>
                  <option value="false">Nu</option>
                </select>
              </label>
              <label>
                Logica filtrelor
                <select
                  value={filters.filter_logic}
                  onChange={(event) => updateFilter("filter_logic", event.target.value)}
                >
                  <option value="and">AND - toate criteriile</option>
                  <option value="or">OR - oricare criteriu</option>
                </select>
              </label>
              <label>
                Sorteaza dupa
                <select
                  value={filters.sort_by}
                  onChange={(event) => updateFilter("sort_by", event.target.value)}
                >
                  <option value="start_at">Data</option>
                  <option value="title">Titlu</option>
                  <option value="category">Categorie</option>
                  <option value="location">Locatie</option>
                  <option value="faculty">Facultate</option>
                </select>
              </label>
              <label>
                Ordine
                <select
                  value={filters.sort_order}
                  onChange={(event) => updateFilter("sort_order", event.target.value)}
                >
                  <option value="asc">Crescator</option>
                  <option value="desc">Descrescator</option>
                </select>
              </label>
            </div>
          </section>

          {eventsLoading ? <p className="empty-state">Se incarca evenimentele publice...</p> : null}
          {eventsError ? <p className="empty-state">{eventsError}</p> : null}

          {!eventsLoading && !eventsError ? (
            <div className="student-grid">
              <div className="student-left">
                <p className="results-note">{`Rezultate gasite: ${events.length}`}</p>

                {viewMode === "list" ? (
                  <div className="events-stack">
                    {events.length === 0 ? (
                      <p className="empty-state">Nu exista evenimente care corespund filtrelor selectate.</p>
                    ) : (
                      events.map((event) => (
                        <EventCard
                          key={event.id}
                          event={event}
                          active={event.id === selectedEventId}
                          onSelect={setSelectedEventId}
                        />
                      ))
                    )}
                  </div>
                ) : (
                  <div className="calendar-card">
                    <div className="calendar-toolbar">
                      <button onClick={() => changeMonth(-1)} type="button">
                        Luna anterioara
                      </button>
                      <strong>
                        {currentMonth.toLocaleDateString("ro-RO", {
                          month: "long",
                          year: "numeric",
                        })}
                      </strong>
                      <button onClick={() => changeMonth(1)} type="button">
                        Luna urmatoare
                      </button>
                    </div>

                    <div className="calendar-weekdays">
                      {["L", "Ma", "Mi", "J", "V", "S", "D"].map((day) => (
                        <span key={day}>{day}</span>
                      ))}
                    </div>

                    <div className="calendar-grid">
                      {monthCells.map((date) => {
                        const key = date.toISOString().slice(0, 10);
                        const dayEvents = eventsByDay.get(key) ?? [];
                        const inCurrentMonth = date.getMonth() === currentMonth.getMonth();

                        return (
                          <button
                            key={key}
                            className={`calendar-cell${inCurrentMonth ? "" : " muted"}`}
                            onClick={() => {
                              if (dayEvents.length > 0) {
                                setSelectedEventId(dayEvents[0].id);
                              }
                            }}
                            type="button"
                          >
                            <span>{date.getDate()}</span>
                            {dayEvents.slice(0, 2).map((event) => (
                              <small key={event.id}>{event.title}</small>
                            ))}
                            {dayEvents.length > 2 ? <small>+{dayEvents.length - 2} altele</small> : null}
                          </button>
                        );
                      })}
                    </div>
                  </div>
                )}
              </div>

              <aside className="event-detail-card">
                {selectedEvent ? (
                  <>
                    <div className="event-detail-top">
                      <span className="event-badge">{selectedEvent.category}</span>
                      <span className="event-mode">
                        {modeLabels[selectedEvent.participation_mode] ?? selectedEvent.participation_mode}
                      </span>
                    </div>
                    <h3>{selectedEvent.title}</h3>
                    <p className="detail-description">{selectedEvent.description}</p>
                    <dl className="detail-list">
                      <div>
                        <dt>Data / ora</dt>
                        <dd>{formatDateRange(selectedEvent)}</dd>
                      </div>
                      <div>
                        <dt>Locatie</dt>
                        <dd>{selectedEvent.location}</dd>
                      </div>
                      <div>
                        <dt>Organizator</dt>
                        <dd>{selectedEvent.organizer_name}</dd>
                      </div>
                      <div>
                        <dt>Participare</dt>
                        <dd>{modeLabels[selectedEvent.participation_mode] ?? selectedEvent.participation_mode}</dd>
                      </div>
                      <div>
                        <dt>Intrare</dt>
                        <dd>{selectedEvent.is_free_entry ? "Libera" : "Restrictionata / pe baza de reguli"}</dd>
                      </div>
                      <div>
                        <dt>Link inscriere</dt>
                        <dd>
                          {selectedEvent.registration_url ? (
                            <a href={selectedEvent.registration_url} target="_blank" rel="noreferrer">
                              Deschide formularul
                            </a>
                          ) : (
                            "Nu este necesara inscrierea."
                          )}
                        </dd>
                      </div>
                      <div>
                        <dt>Cod QR</dt>
                        <dd>
                          {selectedEvent.qr_code_url ? (
                            <a href={selectedEvent.qr_code_url} target="_blank" rel="noreferrer">
                              Vizualizeaza codul QR
                            </a>
                          ) : (
                            "Nu este disponibil."
                          )}
                        </dd>
                      </div>
                    </dl>
                    <div className="calendar-actions">
                      {user?.role === "student" ? (
                        <>
                          <button
                            className="primary-button"
                            disabled={!canEnroll || enrollmentSubmitting}
                            onClick={handleEnrollment}
                            type="button"
                          >
                            {enrollmentButtonLabel}
                          </button>
                          <button
                            className="primary-button secondary"
                            disabled={!canCancelEnrollment || enrollmentSubmitting}
                            onClick={handleEnrollmentCancel}
                            type="button"
                          >
                            {enrollmentSubmitting ? "Se proceseaza..." : "Renunta la inscriere"}
                          </button>
                        </>
                      ) : null}
                      <button
                        className="primary-button"
                        onClick={() => {
                          openGoogleCalendar(selectedEvent.id).catch(() => {
                            setMessage("Nu am putut deschide Google Calendar pentru acest eveniment.");
                          });
                        }}
                        type="button"
                      >
                        Adauga in Google Calendar
                      </button>
                      <button
                        className="primary-button secondary"
                        onClick={() => downloadIcs(selectedEvent.id)}
                        type="button"
                      >
                        Descarca .ics
                      </button>
                      {user?.role === "student" && enrollmentSummary.current_user_status === "registered" ? (
                        <button
                          className="primary-button secondary"
                          onClick={() => openEventTicket(selectedEvent.id)}
                          type="button"
                        >
                          Deschide biletul QR
                        </button>
                      ) : null}
                    </div>

                    {user?.role === "student" ? (
                      <section className="enrollment-card">
                        <div className="feedback-header">
                          <div>
                            <p className="eyebrow">Student / Punctele 8-9</p>
                            <h3>Inscriere si abandonare</h3>
                          </div>
                        </div>
                        {enrollmentLoading ? (
                          <p className="feedback-note">Se verifica statusul inscrierii...</p>
                        ) : (
                          <div className="enrollment-stats">
                            <p>{`Locuri confirmate: ${enrollmentSummary.registered_count}`}</p>
                            <p>{`Lista de asteptare: ${enrollmentSummary.waitlisted_count}`}</p>
                            <p>
                              {enrollmentSummary.capacity === null
                                ? "Capacitate nelimitata"
                                : `Locuri disponibile: ${enrollmentSummary.available_slots}`}
                            </p>
                            <p>
                              {enrollmentSummary.current_user_status
                                ? `Statusul tau: ${enrollmentSummary.current_user_status}`
                                : "Nu esti inscris inca la acest eveniment."}
                            </p>
                          </div>
                        )}
                      </section>
                    ) : null}

                    <section className="feedback-card">
                      <div className="feedback-header">
                        <div>
                          <p className="eyebrow">Student / Punctul 5</p>
                          <h3>Feedback si rating</h3>
                        </div>
                        <div className="feedback-summary">
                          <strong>{averageRating ? `${averageRating}/5` : "Fara rating"}</strong>
                          <span>{`${feedbackEntries.length} feedback-uri`}</span>
                        </div>
                      </div>

                      <section className="sentiment-card">
                        <div className="feedback-header">
                          <div>
                            <p className="eyebrow">Student / Punctul 13</p>
                            <h3>Analiza sentimentelor</h3>
                          </div>
                        </div>
                        {feedbackSentimentLoading ? (
                          <p className="feedback-note">Se analizeaza tonul feedback-urilor...</p>
                        ) : !feedbackSentiment || feedbackSentiment.entries.length === 0 ? (
                          <p className="feedback-note">
                            Nu exista suficiente comentarii pentru analiza sentimentelor.
                          </p>
                        ) : (
                          <>
                            <div className="sentiment-summary">
                              <span className="sentiment-pill positive">{`Pozitive: ${feedbackSentiment.positive}`}</span>
                              <span className="sentiment-pill neutral">{`Neutre: ${feedbackSentiment.neutral}`}</span>
                              <span className="sentiment-pill negative">{`Negative: ${feedbackSentiment.negative}`}</span>
                              <span className="sentiment-pill dominant">
                                {`Dominant: ${sentimentLabels[feedbackSentiment.dominant] ?? feedbackSentiment.dominant}`}
                              </span>
                            </div>
                            <div className="feedback-list">
                              {feedbackSentiment.entries.map((entry) => (
                                <article className="feedback-item" key={`sentiment-${entry.feedback_id}`}>
                                  <div className="feedback-item-top">
                                    <strong>{entry.user_name}</strong>
                                    <span>{`${sentimentLabels[entry.sentiment] ?? entry.sentiment} (${entry.sentiment_score})`}</span>
                                  </div>
                                  <p>{entry.comment || "Fara comentariu suplimentar."}</p>
                                </article>
                              ))}
                            </div>
                          </>
                        )}
                      </section>

                      {canLeaveFeedback ? (
                        <form className="feedback-form" onSubmit={handleFeedbackSubmit}>
                          <label>
                            Rating
                            <select
                              value={feedbackForm.rating}
                              onChange={(event) =>
                                setFeedbackForm((current) => ({
                                  ...current,
                                  rating: event.target.value,
                                }))
                              }
                            >
                              <option value="5">5 - Excelent</option>
                              <option value="4">4 - Foarte bun</option>
                              <option value="3">3 - Bun</option>
                              <option value="2">2 - Slab</option>
                              <option value="1">1 - Foarte slab</option>
                            </select>
                          </label>
                          <label>
                            Comentariu
                            <textarea
                              rows="4"
                              value={feedbackForm.comment}
                              onChange={(event) =>
                                setFeedbackForm((current) => ({
                                  ...current,
                                  comment: event.target.value,
                                }))
                              }
                              placeholder="Cum ti s-a parut evenimentul?"
                            />
                          </label>
                          <button className="primary-button" disabled={feedbackSubmitting} type="submit">
                            {feedbackSubmitting ? "Se salveaza..." : "Trimite feedback"}
                          </button>
                        </form>
                      ) : (
                        <p className="feedback-note">
                          {user?.role !== "student"
                            ? "Feedback-ul poate fi oferit doar de studenti autentificati cu Google."
                            : selectedEventEnded
                              ? "Autentifica-te ca student pentru a trimite feedback."
                              : "Feedback-ul devine disponibil dupa incheierea evenimentului."}
                        </p>
                      )}

                      {feedbackLoading ? (
                        <p className="feedback-note">Se incarca feedback-urile...</p>
                      ) : feedbackEntries.length === 0 ? (
                        <p className="feedback-note">Nu exista inca feedback pentru acest eveniment.</p>
                      ) : (
                        <div className="feedback-list">
                          {feedbackEntries.map((entry) => (
                            <article className="feedback-item" key={entry.id}>
                              <div className="feedback-item-top">
                                <strong>{entry.user_name}</strong>
                                <span>{`${entry.rating}/5`}</span>
                              </div>
                              <p>{entry.comment || "Fara comentariu suplimentar."}</p>
                            </article>
                          ))}
                        </div>
                      )}
                    </section>
                  </>
                ) : (
                  <p className="empty-state">Selecteaza un eveniment pentru a vedea toate detaliile.</p>
                )}
              </aside>
            </div>
          ) : null}
        </section>
      </section>
    </main>
  );
}
