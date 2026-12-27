export type Cell='wall'|'floor'|'exit'|'accessible-exit'|'stairs';
export type Policy='shortest'|'risk'|'adaptive'|'gcn'|'ddqn';
export interface Layout {name:string;width:number;height:number;cells:Cell[];hazards:{cell:number;tick:number}[];closures:{cell:number;tick:number}[]}
export interface Config {population:number;mobility:number;seed:number;max_ticks:number;policy:Policy}
export interface Observation {tick:number;evacuated:number;remaining:number;exposure:number;congested:number}
export interface Frame {type:'frame';tick:number;agents:{id:number;cell:number;restricted:boolean}[];hazard:number[];blocked:number[];forecast:number[];observation:Observation;action:number|null}
export interface Metric {policy:Policy;seed:number;population:number;evacuated:number;success_rate:number;completion_ticks:number|null;elapsed_ticks:number;mean_exposure:number;mean_wait:number;restricted_total:number;restricted_evacuated:number;mean_route_ms:number;mean_exit_ticks:number|null}
export interface Summary {policy:Policy;runs:number;fully_completed:number;success_rate:number;mean_exposure:number;mean_wait:number;mean_completion_ticks:number|null;mean_wall_ms:number}
export interface Experiment {id?:string;design:unknown;summary:Summary[];rows:(Metric&{layout:string;wall_ms:number})[]}
export interface Research {training:{architecture:Record<string,string>;dataset:Record<string,unknown>;gcn_epochs:{epoch:number;weighted_mse:number;mae:number;persistence_mae:number}[];gcn_test:{mae:number;persistence_mae:number;congested_node_mae:number|null;walkable_nodes:number};ddqn_episodes:{episode:number;reward:number;epsilon:number;loss:number|null;success_rate:number}[];torch_version:string};benchmark:Experiment}
export const labels:Record<Policy,string>={shortest:'Shortest path',risk:'Hazard aware',adaptive:'Risk + congestion',gcn:'GCN forecast',ddqn:'Double DQN'};
