/* MIT. Enforce the user's free-commercial, zero-paid-API requirement. */
export const modelExecutionPolicy=Object.freeze({
  schema:'merlin-model-execution-policy/1',
  allowed_license_ids:Object.freeze(['MIT','Apache-2.0']),
  external_api_budget_usd:0,
  runtime_qualified:false,
  code:'MODEL_POLICY_UNQUALIFIED',
  message:'Model calls are paused until the exact free-commercial model license, local runtime and resource budget are verified. No paid API request was sent.'
});
export function requireModelExecution(){
  if(!modelExecutionPolicy.runtime_qualified)throw Error(modelExecutionPolicy.message);
}
