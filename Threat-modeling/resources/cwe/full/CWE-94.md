Source: resources/cwe/original/cwec_latest.xml.zip (cwec_v5.1.xml)

# CWE-94: Improper Control of Generation of Code

```xml
<Weakness xmlns="http://cwe.mitre.org/cwe-8" xmlns:html="http://www.w3.org/1999/xhtml" ID="94" Name="Improper Control of Generation of Code" Abstraction="Base" Structure="Simple" Status="Draft" Diagram="/data/images/CWE-94-Diagram.png">
         <Description>The product constructs all or part of a code segment using externally-influenced input from an upstream component, but it does not neutralize or incorrectly neutralizes special elements that could modify the syntax or behavior of the intended code segment.</Description>
         <Related_Weaknesses>
            <Related_Weakness Nature="ChildOf" CWE_ID="74" View_ID="1000" Ordinal="Primary" />
            <Related_Weakness Nature="ChildOf" CWE_ID="74" View_ID="1003" Ordinal="Primary" />
            <Related_Weakness Nature="ChildOf" CWE_ID="913" View_ID="1000" />
         </Related_Weaknesses>
         <Weakness_Ordinalities>
            <Weakness_Ordinality>
               <Ordinality>Primary</Ordinality>
            </Weakness_Ordinality>
            <Weakness_Ordinality>
               <Ordinality>Resultant</Ordinality>
            </Weakness_Ordinality>
         </Weakness_Ordinalities>
         <Applicable_Platforms>
           <Language Class="Interpreted" Prevalence="Sometimes" />
	   <Language Name="Python" Prevalence="Undetermined" />
			<Technology Name="AI/ML" Prevalence="Undetermined" />
         </Applicable_Platforms>
		 <Alternate_Terms>
            <Alternate_Term>
               <Term>Code Injection</Term>
               <Role>Common-Name</Role>
               <Role>Attack-Focused</Role>
            </Alternate_Term>
		 </Alternate_Terms>
         <Modes_Of_Introduction>
            <Introduction>
               <Phase>Implementation</Phase>
               <Note>REALIZATION: This weakness is caused during implementation of an architectural security tactic.</Note>
            </Introduction>
         </Modes_Of_Introduction>
         <Likelihood_Of_Exploit>Medium</Likelihood_Of_Exploit>
         <Common_Consequences>
            <Consequence>
               <Scope>Access Control</Scope>
               <Impact>Bypass Protection Mechanism</Impact>
               <Note>In some cases, injectable code controls authentication; this may lead to a remote vulnerability.</Note>
            </Consequence>
            <Consequence>
               <Scope>Access Control</Scope>
               <Impact>Gain Privileges or Assume Identity</Impact>
               <Note>Injected code can access resources that the attacker is directly prevented from accessing.</Note>
            </Consequence>
            <Consequence>
               <Scope>Integrity</Scope>
               <Scope>Confidentiality</Scope>
               <Scope>Availability</Scope>
               <Impact>Execute Unauthorized Code or Commands</Impact>
               <Note>When a product allows a user's input to contain code syntax, it might be possible for an attacker to craft the code in such a way that it will alter the intended control flow of the product. As a result, code injection can often result in the execution of arbitrary code. Code injection   attacks can also lead to loss of data integrity in nearly all cases, since the control-plane data injected is always incidental to data recall or writing.</Note>
            </Consequence>
            <Consequence>
               <Scope>Non-Repudiation</Scope>
               <Impact>Hide Activities</Impact>
               <Note>Often the actions performed by injected control code are unlogged.</Note>
            </Consequence>
         </Common_Consequences>
         <Detection_Methods>
           <Detection_Method Detection_Method_ID="DM-14">
             <Method>Automated Static Analysis</Method>
             <Description>Automated static analysis, commonly referred to as Static Application Security Testing (SAST), can find some instances of this weakness by analyzing source code (or binary/compiled code) without having to execute it. Typically, this is done by building a model of data flow and control flow, then searching for potentially-vulnerable patterns that connect "sources" (origins of input) with "sinks" (destinations where the data interacts with external components, a lower layer such as the OS, etc.)</Description>
             <Effectiveness>High</Effectiveness>
           </Detection_Method>
         </Detection_Methods>
         <Potential_Mitigations>
            <Mitigation>
               <Phase>Architecture and Design</Phase>
               <Strategy>Refactoring</Strategy>
               <Description>Refactor your program so that you do not have to dynamically generate code.</Description>
            </Mitigation>
            <Mitigation>
               <Phase>Architecture and Design</Phase>
               <Description>
                  <html:p>Run your code in a "jail" or similar sandbox environment that enforces strict boundaries between the process and the operating system. This may effectively restrict which code can be executed by your product.</html:p>
                  <html:p>Examples include the Unix chroot jail and AppArmor. In general, managed code may provide some protection.</html:p>
                  <html:p>This may not be a feasible solution, and it only limits the impact to the operating system; the rest of your application may still be subject to compromise.</html:p>
                  <html:p>Be careful to avoid CWE-243 and other weaknesses related to jails.</html:p>
               </Description>
            </Mitigation>
            <Mitigation Mitigation_ID="MIT-5">
               <Phase>Implementation</Phase>
               <Strategy>Input Validation</Strategy>
               <Description>
                  <html:p>Assume all input is malicious. Use an "accept known good" input validation strategy, i.e., use a list of acceptable inputs that strictly conform to specifications. Reject any input that does not strictly conform to specifications, or transform it into something that does.</html:p>
                  <html:p>When performing input validation, consider all potentially relevant properties, including length, type of input, the full range of acceptable values, missing or extra inputs, syntax, consistency across related fields, and conformance to business rules. As an example of business rule logic, "boat" may be syntactically valid because it only contains alphanumeric characters, but it is not valid if the input is only expected to contain colors such as "red" or "blue."</html:p>
                  <html:p>Do not rely exclusively on looking for malicious or malformed inputs.  This is likely to miss at least one undesirable input, especially if the code's environment changes. This can give attackers enough room to bypass the intended validation. However, denylists can be useful for detecting potential attacks or determining which inputs are so malformed that they should be rejected outright.</html:p>
                  <html:p>To reduce the likelihood of code injection, use stringent allowlists that limit which constructs are allowed. If you are dynamically constructing code that invokes a function, then verifying that the input is alphanumeric might be insufficient. An attacker might still be able to reference a dangerous function that you did not intend to allow, such as system(), exec(), or exit().</html:p>
               </Description>
            </Mitigation>
            <Mitigation>
               <Phase>Testing</Phase>
               <Description>Use dynamic tools and techniques that interact with the product using large test suites with many diverse inputs, such as fuzz testing (fuzzing), robustness testing, and fault injection. The product's operation may slow down, but it should not become unstable, crash, or generate incorrect results.</Description>
            </Mitigation>
            <Mitigation Mitigation_ID="MIT-32">
               <Phase>Operation</Phase>
               <Strategy>Compilation or Build Hardening</Strategy>
               <Description>Run the code in an environment that performs automatic taint propagation and prevents any command execution that uses tainted variables, such as Perl's "-T" switch. This will force the program to perform validation steps that remove the taint, although you must be careful to correctly validate your inputs so that you do not accidentally mark dangerous inputs as untainted (see CWE-183 and CWE-184).</Description>
            </Mitigation>
            <Mitigation Mitigation_ID="MIT-32">
               <Phase>Operation</Phase>
               <Strategy>Environment Hardening</Strategy>
               <Description>Run the code in an environment that performs automatic taint propagation and prevents any command execution that uses tainted variables, such as Perl's "-T" switch. This will force the program to perform validation steps that remove the taint, although you must be careful to correctly validate your inputs so that you do not accidentally mark dangerous inputs as untainted (see CWE-183 and CWE-184).</Description>
            </Mitigation>
            <Mitigation>
               <Phase>Implementation</Phase>
               <Description>
                  <html:p>For Python programs, it is frequently encouraged to use the ast.literal_eval() function instead of eval, since it is intentionally designed to avoid executing code. However, an adversary could still cause excessive memory or stack consumption via deeply nested structures [REF-1372], so the python documentation discourages use of ast.literal_eval() on untrusted data [REF-1373].</html:p>
               </Description>
			   <Effectiveness>Discouraged Common Practice</Effectiveness>
            </Mitigation>
         </Potential_Mitigations>
         <Demonstrative_Examples>
            <Demonstrative_Example Demonstrative_Example_ID="DX-32">
               <Intro_Text>This example attempts to write user messages to a message file and allow users to view them.</Intro_Text>
               <Example_Code Nature="Bad" Language="PHP">
                  <html:div>$MessageFile = "messages.out";<html:br />if ($_GET["action"] == "NewMessage") {<html:div style="margin-left:1em;">$name = $_GET["name"];<html:br />$message = $_GET["message"];<html:br />$handle = fopen($MessageFile, "a+");<html:br />fwrite($handle, "&lt;b&gt;$name&lt;/b&gt; says '$message'&lt;hr&gt;\n");<html:br />fclose($handle);<html:br />echo "Message Saved!&lt;p&gt;\n";</html:div>}<html:br />else if ($_GET["action"] == "ViewMessages") {<html:div style="margin-left:1em;">include($MessageFile);</html:div>}</html:div>
               </Example_Code>
               <Body_Text>While the programmer intends for the MessageFile to only include data, an attacker can provide a message such as:</Body_Text>
               <Example_Code Nature="Attack">
                  <html:div>name=h4x0r<html:br />message=%3C?php%20system(%22/bin/ls%20-l%22);?%3E</html:div>
               </Example_Code>
               <Body_Text>which will decode to the following:</Body_Text>
               <Example_Code Nature="Attack">
                  <html:div>&lt;?php system("/bin/ls -l");?&gt;</html:div>
               </Example_Code>
               <Body_Text>The programmer thought they were just including the contents of a regular data file, but PHP parsed it and executed the code. Now, this code is executed any time people view messages.</Body_Text>
               <Body_Text>Notice that XSS (CWE-79) is also possible in this situation.</Body_Text>
            </Demonstrative_Example>
            <Demonstrative_Example Demonstrative_Example_ID="DX-31">
               <Intro_Text>edit-config.pl: This CGI script is used to modify settings in a configuration file.</Intro_Text>
               <Example_Code Nature="Bad" Language="Perl">
                  <html:div>use CGI qw(:standard);<html:br />
                     <html:br />sub config_file_add_key {<html:div style="margin-left:1em;">
                        <html:div>my ($fname, $key, $arg) = @_;<html:br />
                           <html:br />
                           <html:i># code to add a field/key to a file goes here</html:i>
                           <html:br />
                        </html:div>
                     </html:div>}<html:br />
                     <html:br />sub config_file_set_key {<html:div style="margin-left:1em;">
                        <html:div>my ($fname, $key, $arg) = @_;<html:br />
                           <html:br />
                           <html:i># code to set key to a particular file goes here</html:i>
                           <html:br />
                        </html:div>
                     </html:div>}<html:br />
                     <html:br />sub config_file_delete_key {<html:div style="margin-left:1em;">
                        <html:div>my ($fname, $key, $arg) = @_;<html:br />
                           <html:br />
                           <html:i># code to delete key from a particular file goes here</html:i>
                           <html:br />
                        </html:div>
                     </html:div>}<html:br />
                     <html:br />sub handleConfigAction {<html:div style="margin-left:1em;">
                        <html:div>my ($fname, $action) = @_;<html:br />my $key = param('key');<html:br />my $val = param('val');<html:br />
                           <html:br />
                           <html:i># this is super-efficient code, especially if you have to invoke</html:i>
                           <html:br />
                           <html:br />
                           <html:br />
                           <html:i># any one of dozens of different functions!</html:i>
                           <html:br />
                           <html:br />my $code = "config_file_$action_key(\$fname, \$key, \$val);";<html:br />eval($code);</html:div>
                     </html:div>}<html:br />
                     <html:br />$configfile = "/home/cwe/config.txt";<html:br />print header;<html:br />if (defined(param('action'))) {<html:div style="margin-left:1em;">handleConfigAction($configfile, param('action'));</html:div>}<html:br />else {<html:div style="margin-left:1em;">print "No action specified!\n";</html:div>}</html:div>
               </Example_Code>
               <Body_Text>The script intends to take the 'action' parameter and invoke one of a variety of functions based on the value of that parameter - config_file_add_key(), config_file_set_key(), or config_file_delete_key(). It could set up a conditional to invoke each function separately, but eval() is a powerful way of doing the same thing in fewer lines of code, especially when a large number of functions or variables are involved. Unfortunately, in this case, the attacker can provide other values in the action parameter, such as:</Body_Text>
               <Example_Code Nature="Attack">
                  <html:div>add_key(",","); system("/bin/ls");</html:div>
               </Example_Code>
               <Body_Text>This would produce the following string in handleConfigAction():</Body_Text>
               <Example_Code Nature="Result">
                  <html:div>config_file_add_key(",","); system("/bin/ls");</html:div>
               </Example_Code>
               <Body_Text>Any arbitrary Perl code could be added after the attacker has "closed off" the construction of the original function call, in order to prevent parsing errors from causing the malicious eval() to fail before the attacker's payload is activated. This particular manipulation would fail after the system() call, because the "_key(\$fname, \$key, \$val)" portion of the string would cause an error, but this is irrelevant to the attack because the payload has already been activated.</Body_Text>
            </Demonstrative_Example>
            <Demonstrative_Example Demonstrative_Example_ID="DX-156">
              <Intro_Text>This simple python3 script asks a user to supply a comma-separated list of numbers as input and adds them together.</Intro_Text>
              <Example_Code Nature="Bad" Language="Python">
                <html:div>
                  def main():<html:br />
                  <html:div style="margin-left:1em;">
                    sum = 0<html:br />
		    try:<html:br />
		    <html:div style="margin-left:1em;">
                      numbers = eval(input("Enter a comma-separated list of numbers: "))<html:br />
		    </html:div>
		    except SyntaxError:<html:br />
		    <html:div style="margin-left:1em;">
		      print("Error: invalid input")<html:br />
		      return
		    </html:div>
                    for num in numbers:<html:br />
                    <html:div style="margin-left:1em;">
                      sum = sum + num<html:br />
                    </html:div>
                    print(f"Sum of {numbers} = {sum}")
                  </html:div>
                  main()
                </html:div>
              </Example_Code>
              <Body_Text>The eval() function can take the user-supplied list and convert it into a Python list object, therefore allowing the programmer to use list comprehension methods to work with the data. However, if code is supplied to the eval() function, it will execute that code. For example, a malicious user could supply the following string:</Body_Text>
              <Example_Code Nature="Attack">
                <html:div>__import__('subprocess').getoutput('rm -r *')</html:div>
              </Example_Code>
              <Body_Text>This would delete all the files in the current directory. For this reason, it is not recommended to use eval() with untrusted input.</Body_Text>
	      <Body_Text>A way to accomplish this without the use of eval() is to apply an integer conversion on the input within a try/except block. If the user-supplied input is not numeric, this will raise a ValueError. By avoiding eval(), there is no opportunity for the input string to be executed as code.</Body_Text>
              <Example_Code Nature="Good" Language="Python">
                <html:div>
                  def main():<html:br />
                  <html:div style="margin-left:1em;">
                    sum = 0<html:br />
                    numbers = input("Enter a comma-separated list of numbers: ").split(",")<html:br />
                    try:<html:br />
                    <html:div style="margin-left:1em;">
                      for num in numbers:<html:br />
                      <html:div style="margin-left:1em;">
                        sum = sum + int(num)<html:br />
                      </html:div>
                      print(f"Sum of {numbers} = {sum}")
                    </html:div>
                    except ValueError:<html:br />
                    <html:div style="margin-left:1em;">
                      print("Error: invalid input")<html:br />
                    </html:div>
                  </html:div>
                  main()
                </html:div>
              </Example_Code>
              <Body_Text>An alternative, commonly-cited mitigation for this kind of weakness is to use the ast.literal_eval() function, since it is intentionally designed to avoid executing code. However, an adversary could still cause excessive memory or stack consumption via deeply nested structures [REF-1372], so the python documentation discourages use of ast.literal_eval() on untrusted data [REF-1373].</Body_Text>
            </Demonstrative_Example>
	    <Demonstrative_Example Demonstrative_Example_ID="DX-236">
	      <Intro_Text>The following code is a workflow job written
	      using YAML. The code attempts to download pull request
	      artifacts, unzip from the artifact called pr.zip and
	      extract the value of the file NR into a variable
	      "pr_number" that will be used later in another job.  It
	      attempts to create a github workflow environment
	      variable, writing to $GITHUB_ENV. The environment
	      variable value is retrieved from an external
	      resource.</Intro_Text>
	      <Example_Code Nature="Bad" Language="Other">
		name: Deploy Preview<html:br />
		jobs:<html:br />
		<html:div style="margin-left:1em;">
		  deploy:<html:br />
		  <html:div style="margin-left:1em;">
		    runs-on: ubuntu-latest<html:br />
		    steps:<html:br />
		    <html:div style="margin-left:1em;">
		      - name: 'Download artifact'<html:br />
		      uses: actions/github-script<html:br />
		      with:<html:br />
		      <html:div style="margin-left:1em;">
			script: |<html:br />
			<html:div style="margin-left:1em;">
			  var artifacts = await github.actions.listWorkflowRunArtifacts({<html:br />
			  <html:div style="margin-left:1em;">
			    owner: context.repo.owner,<html:br />
			    repo: context.repo.repo,<html:br />
			    run_id: ${{ github.event.workflow_run.id }},<html:br />
			  </html:div>
			  });<html:br />
			  var matchPrArtifact = artifacts.data.artifacts.filter((artifact) =&gt; {<html:br />
			  <html:div style="margin-left:1em;">
			    return artifact.name == "pr"<html:br />
			  </html:div>
			  })[0];<html:br />
			  var downloadPr = await github.actions.downloadArtifact({<html:br />
			  <html:div style="margin-left:1em;">
			    owner: context.repo.owner,<html:br />
			    repo: context.repo.repo,<html:br />
			    artifact_id: matchPrArtifact.id,<html:br />
			    archive_format: 'zip',<html:br />
			  </html:div>
			  });<html:br />
			  var fs = require('fs');<html:br />
			  fs.writeFileSync('${{github.workspace}}/pr.zip', Buffer.from(downloadPr.data));<html:br />
			</html:div>
		      </html:div>
		      - run: |<html:br />
		      <html:div style="margin-left:1em;">
			unzip pr.zip<html:br />
			echo "pr_number=$(cat NR)" &gt;&gt; $GITHUB_ENV
		      </html:div>
		    </html:div>
		  </html:div>
		</html:div>
	      </Example_Code>
	      <Body_Text>
	      <html:p>The code does not neutralize the value of the
	      file NR, e.g. by validating that NR only contains a
	      number (CWE-1284). The NR file is attacker controlled
	      because it originates from a pull request that produced
	      pr.zip.</html:p>
	      <html:p>The attacker could escape the existing
	      pr_number and create a new variable using a "\n"
	      (CWE-93) followed by any environment variable to be
	      added such as:</html:p>
	      </Body_Text>
	      <Example_Code Nature="Attack">
		\nNODE_OPTIONS="--experimental-modules --experiments-loader=data:text/javascript,console.log('injected code');//"
	      </Example_Code>
	      <Body_Text>
	      <html:p>This would result in injecting and running
	      javascript code (CWE-94) on the workflow runner with
	      elevated privileges.</html:p>
	      </Body_Text>
	      <Example_Code Nature="Good" Language="Other">
		The code could be modified to validate that the NR
		file only contains a numeric value, or the code could
		retrieve the PR number from a more trusted source.
	      </Example_Code>
	    </Demonstrative_Example>
         </Demonstrative_Examples>
         <Observed_Examples>
            <Observed_Example>
               <Reference>CVE-2023-29374</Reference>
               <Description>Math component in an LLM framework translates user input into a Python
			   expression that is input into the Python exec() method, allowing code
			   execution - one variant of a "prompt injection" attack.</Description>
               <Link>https://www.cve.org/CVERecord?id=CVE-2023-29374</Link>
            </Observed_Example>
            <Observed_Example>
               <Reference>CVE-2024-5565</Reference>
               <Description>Python-based library uses an LLM prompt containing user input to
			   dynamically generate code that is then fed as input into the Python
			   exec() method, allowing code execution - one variant of a "prompt
			   injection" attack.</Description>
               <Link>https://www.cve.org/CVERecord?id=CVE-2024-5565</Link>
            </Observed_Example>
            <Observed_Example>
               <Reference>CVE-2024-4181</Reference>
               <Description>Framework for LLM applications allows eval injection via a crafted response from a hosting provider.</Description>
               <Link>https://www.cve.org/CVERecord?id=CVE-2024-4181</Link>
            </Observed_Example>
            <Observed_Example>
               <Reference>CVE-2022-2054</Reference>
               <Description>Python compiler uses eval() to execute malicious strings as Python code.</Description>
               <Link>https://www.cve.org/CVERecord?id=CVE-2022-2054</Link>
            </Observed_Example>
            <Observed_Example>
               <Reference>CVE-2021-22204</Reference>
               <Description>Chain: regex in EXIF processor code does not correctly determine where a string ends (CWE-625), enabling eval injection (CWE-95), as exploited in the wild per CISA KEV.</Description>
               <Link>https://www.cve.org/CVERecord?id=CVE-2021-22204</Link>
            </Observed_Example>
            <Observed_Example>
               <Reference>CVE-2020-8218</Reference>
               <Description>"Code injection" in VPN product, as exploited in the wild per CISA KEV.</Description>
               <Link>https://www.cve.org/CVERecord?id=CVE-2020-8218</Link>
            </Observed_Example>
            <Observed_Example>
               <Reference>CVE-2008-5071</Reference>
               <Description>Eval injection in PHP program.</Description>
               <Link>https://www.cve.org/CVERecord?id=CVE-2008-5071</Link>
            </Observed_Example>
            <Observed_Example>
               <Reference>CVE-2002-1750</Reference>
               <Description>Eval injection in Perl program.</Description>
               <Link>https://www.cve.org/CVERecord?id=CVE-2002-1750</Link>
            </Observed_Example>
            <Observed_Example>
               <Reference>CVE-2008-5305</Reference>
               <Description>Eval injection in Perl program using an ID that should only contain hyphens and numbers.</Description>
               <Link>https://www.cve.org/CVERecord?id=CVE-2008-5305</Link>
            </Observed_Example>
            <Observed_Example>
               <Reference>CVE-2002-1752</Reference>
               <Description>Direct code injection into Perl eval function.</Description>
               <Link>https://www.cve.org/CVERecord?id=CVE-2002-1752</Link>
            </Observed_Example>
            <Observed_Example>
               <Reference>CVE-2002-1753</Reference>
               <Description>Eval injection in Perl program.</Description>
               <Link>https://www.cve.org/CVERecord?id=CVE-2002-1753</Link>
            </Observed_Example>
            <Observed_Example>
               <Reference>CVE-2005-1527</Reference>
               <Description>Direct code injection into Perl eval function.</Description>
               <Link>https://www.cve.org/CVERecord?id=CVE-2005-1527</Link>
            </Observed_Example>
            <Observed_Example>
               <Reference>CVE-2005-2837</Reference>
               <Description>Direct code injection into Perl eval function.</Description>
               <Link>https://www.cve.org/CVERecord?id=CVE-2005-2837</Link>
            </Observed_Example>
            <Observed_Example>
               <Reference>CVE-2005-1921</Reference>
               <Description>MFV. code injection into PHP eval statement using nested constructs that should not be nested.</Description>
               <Link>https://www.cve.org/CVERecord?id=CVE-2005-1921</Link>
            </Observed_Example>
            <Observed_Example>
               <Reference>CVE-2005-2498</Reference>
               <Description>MFV. code injection into PHP eval statement using nested constructs that should not be nested.</Description>
               <Link>https://www.cve.org/CVERecord?id=CVE-2005-2498</Link>
            </Observed_Example>
            <Observed_Example>
               <Reference>CVE-2005-3302</Reference>
               <Description>Code injection into Python eval statement from a field in a formatted file.</Description>
               <Link>https://www.cve.org/CVERecord?id=CVE-2005-3302</Link>
            </Observed_Example>
            <Observed_Example>
               <Reference>CVE-2007-1253</Reference>
               <Description>Eval injection in Python program.</Description>
               <Link>https://www.cve.org/CVERecord?id=CVE-2007-1253</Link>
            </Observed_Example>
            <Observed_Example>
               <Reference>CVE-2001-1471</Reference>
               <Description>Chain: Resultant eval injection. An invalid value prevents initialization of variables, which can be modified by attacker and later injected into PHP eval statement.</Description>
               <Link>https://www.cve.org/CVERecord?id=CVE-2001-1471</Link>
            </Observed_Example>
            <Observed_Example>
               <Reference>CVE-2002-0495</Reference>
               <Description>Perl code directly injected into CGI library file from parameters to another CGI program.</Description>
               <Link>https://www.cve.org/CVERecord?id=CVE-2002-0495</Link>
            </Observed_Example>
            <Observed_Example>
               <Reference>CVE-2005-1876</Reference>
               <Description>Direct PHP code injection into supporting template file.</Description>
               <Link>https://www.cve.org/CVERecord?id=CVE-2005-1876</Link>
            </Observed_Example>
            <Observed_Example>
               <Reference>CVE-2005-1894</Reference>
               <Description>Direct code injection into PHP script that can be accessed by attacker.</Description>
               <Link>https://www.cve.org/CVERecord?id=CVE-2005-1894</Link>
            </Observed_Example>
            <Observed_Example>
               <Reference>CVE-2003-0395</Reference>
               <Description>PHP code from User-Agent HTTP header directly inserted into log file implemented as PHP script.</Description>
               <Link>https://www.cve.org/CVERecord?id=CVE-2003-0395</Link>
            </Observed_Example>
         </Observed_Examples>
         <Taxonomy_Mappings>
            <Taxonomy_Mapping Taxonomy_Name="PLOVER">
               <Entry_ID>CODE</Entry_ID>
               <Entry_Name>Code Evaluation and Injection</Entry_Name>
            </Taxonomy_Mapping>
			<Taxonomy_Mapping Taxonomy_Name="ISA/IEC 62443">
			  <Entry_ID>Part 4-2</Entry_ID>
			  <Entry_Name>Req CR 3.5</Entry_Name>
			</Taxonomy_Mapping>
			<Taxonomy_Mapping Taxonomy_Name="ISA/IEC 62443">
			  <Entry_ID>Part 3-3</Entry_ID>
			  <Entry_Name>Req SR 3.5</Entry_Name>
			</Taxonomy_Mapping>
			<Taxonomy_Mapping Taxonomy_Name="ISA/IEC 62443">
			  <Entry_ID>Part 4-1</Entry_ID>
			  <Entry_Name>Req SVV-1</Entry_Name>
			</Taxonomy_Mapping>
			<Taxonomy_Mapping Taxonomy_Name="ISA/IEC 62443">
			  <Entry_ID>Part 4-1</Entry_ID>
			  <Entry_Name>Req SVV-3</Entry_Name>
			</Taxonomy_Mapping>
         </Taxonomy_Mappings>
         <Related_Attack_Patterns>
            <Related_Attack_Pattern CAPEC_ID="242" />
            <Related_Attack_Pattern CAPEC_ID="35" />
            <Related_Attack_Pattern CAPEC_ID="77" />
         </Related_Attack_Patterns>
         <References>
            <Reference External_Reference_ID="REF-44" Section="&quot;Sin 3: Web-Client Related Vulnerabilities (XSS).&quot; Page 63" />
            <Reference External_Reference_ID="REF-1372" />
            <Reference External_Reference_ID="REF-1373" Section="ast.literal_eval(node_or_string)" />
         </References>
         <Mapping_Notes>
            <Usage>Allowed-with-Review</Usage>
            <Rationale>This entry is frequently misused for vulnerabilities with a technical impact of "code execution," which does not by itself indicate a root cause weakness, since dozens of weaknesses can enable code execution.</Rationale>
            <Comments>This weakness only applies when the product's functionality intentionally constructs all or part of a code segment. It could be that executing code could be the result of other weaknesses that do not involve the construction of code segments.</Comments>
            <Reasons>
               <Reason Type="Frequent Misuse" />
               <Reason Type="Frequent Misinterpretation" />
            </Reasons>
         </Mapping_Notes>
		 <Notes>
            <Note Type="Theoretical">
	      <html:p>Injection problems encompass a wide variety of issues -- all mitigated in very different ways. For this reason, the most effective way to discuss these weaknesses is to note the distinct features that classify them as injection weaknesses. The most important issue to note is that all injection problems share one thing in common -- i.e., they allow for the injection of control plane data into the user-controlled data plane. This means that the execution of the process may be altered by sending code in through legitimate data channels, using no other mechanism. While buffer overflows, and many other flaws, involve the use of some further issue to gain execution, injection problems need only for the data to be parsed. The most classic instantiations of this category of weakness are SQL injection and format string vulnerabilities.</html:p>
			</Note>
		 </Notes>
         <Content_History>
            <Submission>
               <Submission_Name>PLOVER</Submission_Name>
               <Submission_Date>2006-07-19</Submission_Date>
               <Submission_Version>Draft 3</Submission_Version>
               <Submission_ReleaseDate>2006-07-19</Submission_ReleaseDate>
            </Submission>
            <Modification>
               <Modification_Name>Eric Dalci</Modification_Name>
               <Modification_Organization>Cigital</Modification_Organization>
               <Modification_Date>2008-07-01</Modification_Date>
               <Modification_Version>1.0</Modification_Version>
               <Modification_ReleaseDate>2008-09-09</Modification_ReleaseDate>
               <Modification_Comment>updated Time_of_Introduction</Modification_Comment>
            </Modification>
            <Modification>
               <Modification_Name>CWE Content Team</Modification_Name>
               <Modification_Organization>MITRE</Modification_Organization>
               <Modification_Date>2008-09-08</Modification_Date>
               <Modification_Version>1.0</Modification_Version>
               <Modification_ReleaseDate>2008-09-09</Modification_ReleaseDate>
               <Modification_Comment>updated Applicable_Platforms, Relationships, Research_Gaps, Taxonomy_Mappings</Modification_Comment>
            </Modification>
            <Modification>
               <Modification_Name>CWE Content Team</Modification_Name>
               <Modification_Organization>MITRE</Modification_Organization>
               <Modification_Date>2009-01-12</Modification_Date>
               <Modification_Version>1.2</Modification_Version>
               <Modification_ReleaseDate>2009-01-12</Modification_ReleaseDate>
               <Modification_Comment>updated Common_Consequences, Demonstrative_Examples, Description, Likelihood_of_Exploit, Name, Potential_Mitigations, Relationships</Modification_Comment>
            </Modification>
            <Modification>
               <Modification_Name>CWE Content Team</Modification_Name>
               <Modification_Organization>MITRE</Modification_Organization>
               <Modification_Date>2009-03-10</Modification_Date>
               <Modification_Version>1.3</Modification_Version>
               <Modification_ReleaseDate>2009-03-10</Modification_ReleaseDate>
               <Modification_Comment>updated Potential_Mitigations</Modification_Comment>
            </Modification>
            <Modification>
               <Modification_Name>CWE Content Team</Modification_Name>
               <Modification_Organization>MITRE</Modification_Organization>
               <Modification_Date>2009-05-27</Modification_Date>
               <Modification_Version>1.4</Modification_Version>
               <Modification_ReleaseDate>2009-05-27</Modification_ReleaseDate>
               <Modification_Comment>updated Demonstrative_Examples, Name</Modification_Comment>
            </Modification>
            <Modification>
               <Modification_Name>CWE Content Team</Modification_Name>
               <Modification_Organization>MITRE</Modification_Organization>
               <Modification_Date>2010-02-16</Modification_Date>
               <Modification_Version>1.8</Modification_Version>
               <Modification_ReleaseDate>2010-02-16</Modification_ReleaseDate>
               <Modification_Comment>updated Potential_Mitigations</Modification_Comment>
            </Modification>
            <Modification>
               <Modification_Name>CWE Content Team</Modification_Name>
               <Modification_Organization>MITRE</Modification_Organization>
               <Modification_Date>2010-06-21</Modification_Date>
               <Modification_Version>1.9</Modification_Version>
               <Modification_ReleaseDate>2010-06-21</Modification_ReleaseDate>
               <Modification_Comment>updated Description, Potential_Mitigations</Modification_Comment>
            </Modification>
            <Modification>
               <Modification_Name>CWE Content Team</Modification_Name>
               <Modification_Organization>MITRE</Modification_Organization>
               <Modification_Date>2011-03-29</Modification_Date>
               <Modification_Version>1.12</Modification_Version>
               <Modification_ReleaseDate>2011-03-30</Modification_ReleaseDate>
               <Modification_Comment>updated Name</Modification_Comment>
            </Modification>
            <Modification>
               <Modification_Name>CWE Content Team</Modification_Name>
               <Modification_Organization>MITRE</Modification_Organization>
               <Modification_Date>2011-06-01</Modification_Date>
               <Modification_Version>1.13</Modification_Version>
               <Modification_ReleaseDate>2011-06-01</Modification_ReleaseDate>
               <Modification_Comment>updated Common_Consequences</Modification_Comment>
            </Modification>
            <Modification>
               <Modification_Name>CWE Content Team</Modification_Name>
               <Modification_Organization>MITRE</Modification_Organization>
               <Modification_Date>2012-05-11</Modification_Date>
               <Modification_Version>2.2</Modification_Version>
               <Modification_ReleaseDate>2012-05-15</Modification_ReleaseDate>
               <Modification_Comment>updated Common_Consequences, Demonstrative_Examples, Observed_Examples, References, Relationships</Modification_Comment>
            </Modification>
            <Modification>
               <Modification_Name>CWE Content Team</Modification_Name>
               <Modification_Organization>MITRE</Modification_Organization>
               <Modification_Date>2012-10-30</Modification_Date>
               <Modification_Version>2.3</Modification_Version>
               <Modification_ReleaseDate>2012-10-30</Modification_ReleaseDate>
               <Modification_Comment>updated Potential_Mitigations</Modification_Comment>
            </Modification>
            <Modification>
               <Modification_Name>CWE Content Team</Modification_Name>
               <Modification_Organization>MITRE</Modification_Organization>
               <Modification_Date>2013-02-21</Modification_Date>
               <Modification_Version>2.4</Modification_Version>
               <Modification_ReleaseDate>2013-02-21</Modification_ReleaseDate>
               <Modification_Comment>updated Relationships</Modification_Comment>
            </Modification>
            <Modification>
               <Modification_Name>CWE Content Team</Modification_Name>
               <Modification_Organization>MITRE</Modification_Organization>
               <Modification_Date>2014-07-30</Modification_Date>
               <Modification_Version>2.8</Modification_Version>
               <Modification_ReleaseDate>2014-07-31</Modification_ReleaseDate>
               <Modification_Comment>updated Relationships</Modification_Comment>
            </Modification>
            <Modification>
               <Modification_Name>CWE Content Team</Modification_Name>
               <Modification_Organization>MITRE</Modification_Organization>
               <Modification_Date>2015-12-07</Modification_Date>
               <Modification_Version>2.9</Modification_Version>
               <Modification_ReleaseDate>2015-12-07</Modification_ReleaseDate>
               <Modification_Comment>updated Relationships</Modification_Comment>
            </Modification>
            <Modification>
               <Modification_Name>CWE Content Team</Modification_Name>
               <Modification_Organization>MITRE</Modification_Organization>
               <Modification_Date>2017-11-08</Modification_Date>
               <Modification_Version>3.0</Modification_Version>
               <Modification_ReleaseDate>2017-11-08</Modification_ReleaseDate>
               <Modification_Comment>updated Demonstrative_Examples, Modes_of_Introduction, Relationships</Modification_Comment>
            </Modification>
				<Modification>
					<Modification_Name>CWE Content Team</Modification_Name>
					<Modification_Organization>MITRE</Modification_Organization>
					<Modification_Date>2019-06-20</Modification_Date>
					<Modification_Version>3.3</Modification_Version>
					<Modification_ReleaseDate>2019-06-20</Modification_ReleaseDate>
					<Modification_Comment>updated Related_Attack_Patterns, Type</Modification_Comment>
				</Modification>
				<Modification>
					<Modification_Name>CWE Content Team</Modification_Name>
					<Modification_Organization>MITRE</Modification_Organization>
					<Modification_Date>2019-09-19</Modification_Date>
					<Modification_Version>3.4</Modification_Version>
					<Modification_ReleaseDate>2019-09-19</Modification_ReleaseDate>
					<Modification_Comment>updated Relationships</Modification_Comment>
				</Modification>
				<Modification>
					<Modification_Name>CWE Content Team</Modification_Name>
					<Modification_Organization>MITRE</Modification_Organization>
					<Modification_Date>2020-02-24</Modification_Date>
					<Modification_Version>4.0</Modification_Version>
					<Modification_ReleaseDate>2020-02-24</Modification_ReleaseDate>
					<Modification_Comment>updated Potential_Mitigations, Relationships</Modification_Comment>
				</Modification>
				<Modification>
					<Modification_Name>CWE Content Team</Modification_Name>
					<Modification_Organization>MITRE</Modification_Organization>
					<Modification_Date>2020-06-25</Modification_Date>
					<Modification_Version>4.1</Modification_Version>
					<Modification_ReleaseDate>2020-06-25</Modification_ReleaseDate>
					<Modification_Comment>updated Potential_Mitigations</Modification_Comment>
				</Modification>
				<Modification>
					<Modification_Name>CWE Content Team</Modification_Name>
					<Modification_Organization>MITRE</Modification_Organization>
					<Modification_Date>2020-08-20</Modification_Date>
					<Modification_Version>4.2</Modification_Version>
					<Modification_ReleaseDate>2020-08-20</Modification_ReleaseDate>
					<Modification_Comment>updated Relationships</Modification_Comment>
				</Modification>
				<Modification>
					<Modification_Name>CWE Content Team</Modification_Name>
					<Modification_Organization>MITRE</Modification_Organization>
					<Modification_Date>2021-03-15</Modification_Date>
					<Modification_Version>4.4</Modification_Version>
					<Modification_ReleaseDate>2021-03-15</Modification_ReleaseDate>
					<Modification_Comment>updated Demonstrative_Examples</Modification_Comment>
				</Modification>
				<Modification>
					<Modification_Name>CWE Content Team</Modification_Name>
					<Modification_Organization>MITRE</Modification_Organization>
					<Modification_Date>2021-07-20</Modification_Date>
					<Modification_Version>4.5</Modification_Version>
					<Modification_ReleaseDate>2021-07-20</Modification_ReleaseDate>
					<Modification_Comment>updated Relationships</Modification_Comment>
				</Modification>
				<Modification>
					<Modification_Name>CWE Content Team</Modification_Name>
					<Modification_Organization>MITRE</Modification_Organization>
					<Modification_Date>2021-10-28</Modification_Date>
					<Modification_Version>4.6</Modification_Version>
					<Modification_ReleaseDate>2021-10-28</Modification_ReleaseDate>
					<Modification_Comment>updated Relationships</Modification_Comment>
				</Modification>
				<Modification>
					<Modification_Name>CWE Content Team</Modification_Name>
					<Modification_Organization>MITRE</Modification_Organization>
					<Modification_Date>2022-04-28</Modification_Date>
					<Modification_Version>4.7</Modification_Version>
					<Modification_ReleaseDate>2022-04-28</Modification_ReleaseDate>
					<Modification_Comment>updated Research_Gaps</Modification_Comment>
				</Modification>
				<Modification>
					<Modification_Name>CWE Content Team</Modification_Name>
					<Modification_Organization>MITRE</Modification_Organization>
					<Modification_Date>2022-06-28</Modification_Date>
					<Modification_Version>4.8</Modification_Version>
					<Modification_ReleaseDate>2022-06-28</Modification_ReleaseDate>
					<Modification_Comment>updated Observed_Examples, Relationships</Modification_Comment>
				</Modification>
				<Modification>
					<Modification_Name>CWE Content Team</Modification_Name>
					<Modification_Organization>MITRE</Modification_Organization>
					<Modification_Date>2022-10-13</Modification_Date>
					<Modification_Version>4.9</Modification_Version>
					<Modification_ReleaseDate>2022-10-13</Modification_ReleaseDate>
					<Modification_Comment>updated Observed_Examples</Modification_Comment>
				</Modification>
				<Modification>
					<Modification_Name>CWE Content Team</Modification_Name>
					<Modification_Organization>MITRE</Modification_Organization>
					<Modification_Date>2023-01-31</Modification_Date>
					<Modification_Version>4.10</Modification_Version>
					<Modification_ReleaseDate>2023-01-31</Modification_ReleaseDate>
					<Modification_Comment>updated Demonstrative_Examples, Description, Potential_Mitigations, Relationships</Modification_Comment>
				</Modification>
				<Modification>
					<Modification_Name>CWE Content Team</Modification_Name>
					<Modification_Organization>MITRE</Modification_Organization>
					<Modification_Date>2023-04-27</Modification_Date>
					<Modification_Version>4.11</Modification_Version>
					<Modification_ReleaseDate>2023-04-27</Modification_ReleaseDate>
					<Modification_Comment>updated Demonstrative_Examples, Detection_Factors, Relationships, Time_of_Introduction</Modification_Comment>
				</Modification>
				<Modification>
					<Modification_Name>CWE Content Team</Modification_Name>
					<Modification_Organization>MITRE</Modification_Organization>
					<Modification_Date>2023-06-29</Modification_Date>
					<Modification_Version>4.12</Modification_Version>
					<Modification_ReleaseDate>2023-06-29</Modification_ReleaseDate>
					<Modification_Comment>updated Mapping_Notes, Relationships, Taxonomy_Mappings</Modification_Comment>
				</Modification>
				<Modification>
					<Modification_Name>CWE Content Team</Modification_Name>
					<Modification_Organization>MITRE</Modification_Organization>
					<Modification_Date>2024-02-29</Modification_Date>
					<Modification_Version>4.14</Modification_Version>
					<Modification_ReleaseDate>2024-02-29</Modification_ReleaseDate>
					<Modification_Comment>updated Demonstrative_Examples, Potential_Mitigations, References</Modification_Comment>
				</Modification>
				<Modification>
					<Modification_Name>CWE Content Team</Modification_Name>
					<Modification_Organization>MITRE</Modification_Organization>
					<Modification_Date>2024-07-16</Modification_Date>
					<Modification_Version>4.15</Modification_Version>
					<Modification_ReleaseDate>2024-07-16</Modification_ReleaseDate>
					<Modification_Comment>updated Applicable_Platforms, Observed_Examples</Modification_Comment>
				</Modification>
				<Modification>
					<Modification_Name>CWE Content Team</Modification_Name>
					<Modification_Organization>MITRE</Modification_Organization>
					<Modification_Date>2024-11-19</Modification_Date>
					<Modification_Version>4.16</Modification_Version>
					<Modification_ReleaseDate>2024-11-19</Modification_ReleaseDate>
					<Modification_Comment>updated Mapping_Notes, Relationships</Modification_Comment>
				</Modification>
				<Modification>
					<Modification_Name>CWE Content Team</Modification_Name>
					<Modification_Organization>MITRE</Modification_Organization>
					<Modification_Date>2025-04-03</Modification_Date>
					<Modification_Version>4.17</Modification_Version>
					<Modification_ReleaseDate>2025-04-03</Modification_ReleaseDate>
					<Modification_Comment>updated Alternate_Terms, Common_Consequences, Description, Diagram, Theoretical_Notes</Modification_Comment>
				</Modification>
				<Modification>
					<Modification_Name>CWE Content Team</Modification_Name>
					<Modification_Organization>MITRE</Modification_Organization>
					<Modification_Date>2025-12-11</Modification_Date>
					<Modification_Version>4.19</Modification_Version>
					<Modification_ReleaseDate>2025-12-11</Modification_ReleaseDate>
					<Modification_Comment>updated Demonstrative_Examples, Relationships, Weakness_Ordinalities</Modification_Comment>
				</Modification>
				<Modification>
					<Modification_Name>CWE Content Team</Modification_Name>
					<Modification_Organization>MITRE</Modification_Organization>
					<Modification_Date>2026-04-30</Modification_Date>
					<Modification_Version>4.20</Modification_Version>
					<Modification_ReleaseDate>2026-04-30</Modification_ReleaseDate>
					<Modification_Comment>updated Potential_Mitigations, Relationships</Modification_Comment>
				</Modification>
				<Modification>
					<Modification_Name>CWE Content Team</Modification_Name>
					<Modification_Organization>MITRE</Modification_Organization>
					<Modification_Date>2026-10-28</Modification_Date>
					<Modification_Version>5.0</Modification_Version>
					<Modification_ReleaseDate>2026-10-28</Modification_ReleaseDate>
					<Modification_Comment>updated Applicable_Platforms, Name</Modification_Comment>
				</Modification>
				<Modification>
					<Modification_Name>CWE Content Team</Modification_Name>
					<Modification_Organization>MITRE</Modification_Organization>
					<Modification_Date>2026-12-16</Modification_Date>
					<Modification_Version>5.1</Modification_Version>
					<Modification_ReleaseDate>2026-12-16</Modification_ReleaseDate>
					<Modification_Comment>updated Relationships</Modification_Comment>
				</Modification>
				<Contribution Type="Content">
				  <Contribution_Name>"Mapping CWE to 62443" Sub-Working Group</Contribution_Name>
				  <Contribution_Organization>CWE-CAPEC ICS/OT SIG</Contribution_Organization>
				  <Contribution_Date>2023-06-29</Contribution_Date>
				  <Contribution_Version>4.12</Contribution_Version>
				  <Contribution_ReleaseDate>2023-06-29</Contribution_ReleaseDate>
				  <Contribution_Comment>Suggested mappings to ISA/IEC 62443.</Contribution_Comment>
				</Contribution>
				<Contribution Type="Content">
				  <Contribution_Name>Abhi Balakrishnan</Contribution_Name>
				  <Contribution_Date>2024-02-29</Contribution_Date>
				  <Contribution_Version>4.17</Contribution_Version>
				  <Contribution_ReleaseDate>2025-04-03</Contribution_ReleaseDate>
				  <Contribution_Comment>Contributed usability diagram concepts used by the CWE team.</Contribution_Comment>
				</Contribution>
				<Contribution Type="Feedback">
				  <Contribution_Name>Matthew A. Pagan</Contribution_Name>
				  <Contribution_Organization>Spectrum</Contribution_Organization>
				  <Contribution_Date>2025-08-22</Contribution_Date>
				  <Contribution_Version>4.19</Contribution_Version>
				  <Contribution_ReleaseDate>2025-12-11</Contribution_ReleaseDate>
				  <Contribution_Comment>Discovered a syntax issue in the Python3 demox (DX-156) and suggested a fix</Contribution_Comment>
				</Contribution>
            <Previous_Entry_Name Date="2009-01-12">Code Injection</Previous_Entry_Name>
            <Previous_Entry_Name Date="2009-05-27">Failure to Control Generation of Code (aka 'Code Injection')</Previous_Entry_Name>
            <Previous_Entry_Name Date="2011-03-29">Failure to Control Generation of Code ('Code Injection')</Previous_Entry_Name>
			<Previous_Entry_Name Date="2026-10-28">Improper Control of Generation of Code ('Code Injection')</Previous_Entry_Name>
         </Content_History>
      </Weakness>
```
