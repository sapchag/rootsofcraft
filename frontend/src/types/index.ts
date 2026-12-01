export interface Program {
  id: string;
  title: string;
  description: string;
  age_min: number;
  age_max: number;
  duration_minutes: number;
  tree_type: string | null;
  craft_type: string | null;
}

export interface ProgramDetail extends Program {
  scenario: string;
  required_tools: string[];
  safety_instructions: string;
  video_url: string | null;
  presentation_url: string | null;
  quiz: {
    title: string | null;
    questions_count: number;
  } | null;
  materials: Material[];
}

export interface Material {
  name: string;
  material_type: string;
  url: string;
}

export interface MaterialItem {
  name: string;
  material_type: string;
  url: string;
}

export interface CatalogFilters {
  age?: string;
  tree_type?: string;
  max_duration?: string;
}

export interface MatchParams {
  age: number;
  participants_count: number;
  duration_minutes: number;
  available_tools: string[];
  venue_conditions: string;
}

export interface MatchResult {
  program_id: string;
  title: string;
  score: number;
  reasons: string[];
}

export interface MatchResponse {
  matches: MatchResult[];
  data_gaps: string[];
}

export interface ChatSource {
  title: string;
  relevance: number;
}

export interface ChatResponse {
  answer: string;
  sources: ChatSource[];
  confidence: number;
}

export interface CalculatorItem {
  name: string;
  quantity_per_person: number;
  total_quantity: number;
  unit: string;
}

export interface CalculatorResponse {
  items: CalculatorItem[];
  notes: string[];
}

export interface SessionCreate {
  specialist_id: string;
  program_id: string;
  date: string;
  venue: string;
  participants_count: number;
  comment: string;
  photo_url?: string;
}

export interface SessionCreated {
  id: string;
  quality: string[];
}

export interface Session {
  id: string;
  program_id: string;
  date: string;
  venue: string;
  participants_count: number;
  comment?: string;
}