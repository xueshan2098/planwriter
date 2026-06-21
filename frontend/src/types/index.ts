export interface User {
  id: number;
  username: string;
  display_name: string;
  role: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user_id: number;
  display_name: string;
}

export interface Session {
  id: string;
  title: string;
  model_name: string;
  template_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface ChatMessage {
  id: number;
  session_id: string;
  role: 'user' | 'assistant' | 'tool';
  content: string;
  tool_calls: ToolCall[] | null;
  tokens: number;
  created_at: string;
}

export interface ToolCall {
  name: string;
  args: Record<string, unknown>;
  result?: string;
}

export interface Template {
  id: string;
  name: string;
  type: 'preset' | 'user';
  category: string;
  version: number;
  content: unknown;
  variables: VariableDef[];
}

export interface VariableDef {
  name: string;
  type: 'user_input' | 'ai_gen' | 'mixed';
  default_value?: string;
  description: string;
}

export interface DocTask {
  id: string;
  session_id: string;
  type: 'word' | 'pptx';
  status: 'pending' | 'running' | 'done' | 'failed';
  progress: number;
  result_path: string | null;
  error: string | null;
}

export interface ModelConfig {
  id: number;
  name: string;
  provider: string;
  model_id: string;
  params: Record<string, unknown>;
  priority: number;
  enabled: boolean;
}

export interface Skill {
  id: string;
  name: string;
  version: string;
  description: string;
  author: string;
  enabled: boolean;
  config_schema: Record<string, { type: string; description?: string; default?: string; required?: boolean }>;
  user_config: Record<string, string>;
}

export interface MCPServer {
  id: string;
  name: string;
  command: string;
  status: 'running' | 'stopped' | 'error';
  tools: ToolDef[];
}

export interface ToolDef {
  name: string;
  description: string;
  parameters: Record<string, unknown>;
}
