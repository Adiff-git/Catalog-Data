import pathlib,subprocess,json
root=pathlib.Path('.').resolve();work=root/'demo/target/pa3-review/Frontend-SWE';git=work/'.git'
head='633aa14542c9373129769d25f16babde501dcfc9';recovery=root/'.private/swagger-ui/frontend-recovery.git'
assert not (git/'HEAD').exists() and not (git/'index').exists() and not (work/'.env.example').exists()
# Recover only the one missing tracked example from the previously recorded clean
# commit. Existing working files are never replaced or reset.
subprocess.run(['git','--git-dir='+str(recovery),'--work-tree='+str(work),'checkout-index','--','.env.example'],check=True)
assert (git/'refs/heads/submission-source').read_text().strip()==head
(git/'HEAD').write_bytes(b'ref: refs/heads/submission-source\n')
(git/'config').write_bytes(b'[core]\n\trepositoryformatversion = 0\n\tfilemode = false\n\tbare = false\n\tlogallrefupdates = true\n\tsymlinks = false\n\tignorecase = true\n')
subprocess.run(['git','-C',str(work),'read-tree',head],check=True)
status=subprocess.check_output(['git','-C',str(work),'status','--porcelain'],text=True)
assert not status,status
fsck=subprocess.run(['git','-C',str(work),'fsck','--no-progress'],capture_output=True,text=True)
assert fsck.returncode==0
report={'result':'PASS','scope':'Repair after Maven clean encountered an old scratch checkout under build output','restored_commit':head,'working_tree_status':'CLEAN','git_fsck_exit':fsck.returncode,'existing_source_files_overwritten':0,'missing_tracked_files_restored':['.env.example'],'metadata':'Recovered HEAD/index and basic local Git configuration; original remote configuration was unavailable','no_further_broad_cleanup':True}
(root/'.private/swagger-ui/scratch-recovery.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report))
