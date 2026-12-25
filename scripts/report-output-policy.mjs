import path from 'node:path';
export function requireNotesReportOutput(stateFile,output){
 const dir=path.dirname(path.resolve(stateFile)),project=path.basename(dir)==='notes'?path.dirname(dir):dir,notes=path.join(project,'notes'),target=path.resolve(output),relative=path.relative(notes,target);
 if(!relative||relative==='..'||relative.startsWith('..'+path.sep)||path.isAbsolute(relative)||path.extname(target)!=='.md')throw Error('Project retrospective/timing/efficiency reports must be Markdown under notes/; qa/ is for artifact-review evidence, final/ for audience deliverables.');
 return target;
}
