import axios from 'axios';
import type { Case } from '@/data/types';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: { 'Content-Type': 'application/json' },
});

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('facelink_access_token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config as (typeof error.config & { _retry?: boolean }) | undefined;
    const refreshToken = localStorage.getItem('facelink_refresh_token');
    if (
      error.response?.status === 401 &&
      original &&
      !original._retry &&
      refreshToken &&
      !String(original.url || '').includes('/auth/')
    ) {
      original._retry = true;
      try {
        const { data } = await axios.post(`${API_BASE_URL}/auth/refresh`, {
          refresh_token: refreshToken,
        });
        localStorage.setItem('facelink_access_token', data.access_token);
        localStorage.setItem('facelink_refresh_token', data.refresh_token);
        original.headers = original.headers || {};
        original.headers.Authorization = `Bearer ${data.access_token}`;
        return apiClient(original);
      } catch {
        /* Fall through to the session reset below. */
      }
    }
    if (error.response?.status === 401) {
      localStorage.removeItem('facelink_access_token');
      localStorage.removeItem('facelink_refresh_token');
      if (
        window.location.pathname.startsWith('/officer/') &&
        window.location.pathname !== '/officer/login'
      ) {
        window.location.assign('/officer/login');
      }
    }
    return Promise.reject(error);
  },
);

type PageResponse<T> = { items: T[]; page: number; page_size: number; total: number };
type ApiCase = {
  case_id: string;
  person: { first_name: string; last_name: string; date_of_birth?: string };
  last_seen: { location?: { city?: string; address?: string }; at?: string };
  status: string;
  priority: string;
  updated_at?: string;
  reference_images?: Array<{ secure_url?: string; path?: string }>;
};

function mapCase(item: ApiCase): Case {
  const referenceImages = (item.reference_images || [])
    .map((image) => image.secure_url || image.path || '')
    .filter(Boolean);
  const age = item.person.date_of_birth
    ? Math.max(0, new Date().getFullYear() - new Date(item.person.date_of_birth).getFullYear())
    : 0;
  return {
    id: item.case_id,
    name: `${item.person.first_name} ${item.person.last_name}`,
    age,
    city: item.last_seen.location?.city || item.last_seen.location?.address || 'Unknown location',
    lastSeen: item.last_seen.at ? new Date(item.last_seen.at).toLocaleDateString() : 'Unknown',
    status:
      item.status === 'under_review'
        ? 'Under review'
        : item.status === 'found'
          ? 'Resolved'
          : item.status === 'active'
            ? 'Active'
            : 'Pending',
    priority: item.priority,
    image: referenceImages[0] || '',
    referenceImages,
    updated: item.updated_at ? new Date(item.updated_at).toLocaleString() : 'Recently',
  };
}

export const api = {
  auth: {
    async login(email: string, password: string) {
      const { data } = await apiClient.post('/auth/login', { email, password });
      localStorage.setItem('facelink_access_token', data.access_token);
      localStorage.setItem('facelink_refresh_token', data.refresh_token);
      return data;
    },
    async me() {
      return (await apiClient.get('/auth/me')).data;
    },
    logout() {
      localStorage.removeItem('facelink_access_token');
      localStorage.removeItem('facelink_refresh_token');
    },
  },
  cases: {
    async list(params?: {
      status?: string;
      page?: number;
      page_size?: number;
    }): Promise<PageResponse<Case>> {
      const { data } = await apiClient.get<PageResponse<ApiCase>>('/cases/', { params });
      return { ...data, items: data.items.map(mapCase) };
    },
    async get(caseId: string) {
      return mapCase((await apiClient.get<ApiCase>(`/cases/${caseId}`)).data);
    },
    async reindex(caseId: string) {
      return (await apiClient.post(`/cases/${caseId}/reindex`)).data;
    },
    async create(payload: unknown) {
      return (await apiClient.post('/cases/', payload)).data;
    },
    async createWithImages(payload: FormData) {
      return (
        await apiClient.post('/cases/with-images', payload, {
          headers: { 'Content-Type': 'multipart/form-data' },
        })
      ).data;
    },
    async update(caseId: string, payload: unknown) {
      return (await apiClient.patch(`/cases/${caseId}`, payload)).data;
    },
    async updateStatus(caseId: string, status: string) {
      return (await apiClient.patch(`/cases/${caseId}/status`, { status })).data;
    },
  },
  matches: {
    async list(params?: { status?: string; case_id?: string }) {
      return (await apiClient.get('/matches/', { params })).data;
    },
    async get(matchId: string) {
      return (await apiClient.get(`/matches/${matchId}`)).data;
    },
    async decide(matchId: string, decision: 'confirm' | 'reject' | 'escalate', notes?: string) {
      return (await apiClient.post(`/matches/${matchId}/decision`, { decision, notes })).data;
    },
  },
  notifications: {
    async list(params?: { unread_only?: boolean }) {
      return (await apiClient.get('/notifications/', { params })).data;
    },
    async unreadCount() {
      return (await apiClient.get('/notifications/unread-count')).data;
    },
    async markRead(notificationId: string) {
      return (await apiClient.patch(`/notifications/${notificationId}/read`, { is_read: true }))
        .data;
    },
  },
  analytics: {
    async dashboard() {
      return (await apiClient.get('/analytics/dashboard')).data;
    },
  },
  maps: {
    async markers() {
      return (await apiClient.get('/maps/markers')).data;
    },
    async missingPersons() {
      return (await apiClient.get('/maps/missing-persons')).data;
    },
    async sightings() {
      return (await apiClient.get('/maps/sightings')).data;
    },
    async matches() {
      return (await apiClient.get('/maps/matches')).data;
    },
    async cameras() {
      return (await apiClient.get('/maps/cameras')).data;
    },
  },
  sightings: {
    async list(params?: { status?: string }) {
      return (await apiClient.get('/sightings/', { params })).data;
    },
    async get(sightingId: string) {
      return (await apiClient.get(`/sightings/${sightingId}`)).data;
    },
    async create(formData: FormData) {
      return (
        await apiClient.post('/sightings/', formData, {
          headers: { 'Content-Type': 'multipart/form-data' },
        })
      ).data;
    },
  },
  cctv: {
    async upload(formData: FormData) {
      return (
        await apiClient.post('/cctv/upload', formData, {
          headers: { 'Content-Type': 'multipart/form-data' },
        })
      ).data;
    },
  },
  surveillance: {
    async cameras() {
      return (await apiClient.get('/surveillance/cameras')).data;
    },
    async createCamera(payload: unknown) {
      return (await apiClient.post('/surveillance/cameras', payload)).data;
    },
    async deleteCamera(cameraId: string) {
      return (await apiClient.delete(`/surveillance/cameras/${cameraId}`)).data;
    },
    async start(cameraId: string) {
      return (await apiClient.post(`/surveillance/cameras/${cameraId}/start`)).data;
    },
    async stop(cameraId: string) {
      return (await apiClient.post(`/surveillance/cameras/${cameraId}/stop`)).data;
    },
    async reconnect(cameraId: string) {
      return (await apiClient.post(`/surveillance/cameras/${cameraId}/reconnect`)).data;
    },
    async snapshot(cameraId: string): Promise<Blob> {
      return (await apiClient.get(`/surveillance/cameras/${cameraId}/snapshot`, { responseType: 'blob' }))
        .data;
    },
    async detections(params?: { status?: string }) {
      return (await apiClient.get('/surveillance/detections', { params })).data;
    },
    async tracks(params?: { camera_id?: string }) {
      return (await apiClient.get('/surveillance/tracks', { params })).data;
    },
    async review(detectionId: string, decision: 'reviewed' | 'dismissed') {
      return (
        await apiClient.patch(`/surveillance/detections/${detectionId}`, null, {
          params: { decision },
        })
      ).data;
    },
    async settings() {
      return (await apiClient.get('/surveillance/settings')).data;
    },
  },
};
