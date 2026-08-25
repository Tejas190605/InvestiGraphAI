export interface User {
  id: string;
  username: string;
  email: string;
  roles: string[];
  is_active: boolean;
  last_login_at: string | null;
}

export interface SessionResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface ApiError {
  error: {
    code: string;
    message: string;
    request_id?: string;
  };
}
