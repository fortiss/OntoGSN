import java.io.File;
import java.io.PrintStream;
import java.lang.reflect.Method;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Comparator;
import java.util.List;

import org.semanticweb.owlapi.apibinding.OWLManager;
import org.semanticweb.owlapi.io.FileDocumentSource;
import org.semanticweb.owlapi.model.IRI;
import org.semanticweb.owlapi.model.OWLAnnotation;
import org.semanticweb.owlapi.model.OWLAxiom;
import org.semanticweb.owlapi.model.OWLEntity;
import org.semanticweb.owlapi.model.OWLLiteral;
import org.semanticweb.owlapi.model.OWLObject;
import org.semanticweb.owlapi.model.OWLOntology;
import org.semanticweb.owlapi.model.OWLOntologyLoaderConfiguration;
import org.semanticweb.owlapi.model.OWLOntologyManager;
import org.semanticweb.owlapi.model.SWRLRule;
import org.semanticweb.owlapi.profiles.OWL2DLProfile;
import org.semanticweb.owlapi.profiles.OWL2ELProfile;
import org.semanticweb.owlapi.profiles.OWL2QLProfile;
import org.semanticweb.owlapi.profiles.OWL2RLProfile;
import org.semanticweb.owlapi.profiles.OWLProfile;
import org.semanticweb.owlapi.profiles.OWLProfileReport;
import org.semanticweb.owlapi.profiles.OWLProfileViolation;
import org.semanticweb.owlapi.util.SimpleIRIMapper;

/**
 * The Java side of development/dev_tools/profile_check.py: the OWL 2 profile
 * checker of the OWL API, over one ontology and its imports closure.
 *
 *   java -cp <owlapi jar> ProfileCheck.java <name> <root file> [--local <file>]... [--ignore <iri>]...
 *
 * It is written for the OWL API 3.4.3 that owlready2 bundles with its Pellet,
 * and Java runs it from the source, so there is no compile step. Each --local
 * file is an ontology that the root file imports. It is loaded first, so the
 * import resolves to the file and not to the network. Each --ignore IRI is an
 * import that is not followed. An import that is neither local nor ignored is
 * fetched, so the caller names every import.
 *
 * The output is one JSON object per line, in UTF-8, each line starting with
 * "@@" so that the log lines of a library cannot be mistaken for it:
 *
 *   {"graph": ..., "loaded": [the ontology IRIs], "axioms": n, "logicalAxioms": n}
 *   {"graph": ..., "profile": "OWL 2 DL", "inProfile": false, "violations": n}
 *   {"graph": ..., "kind": ..., "ontology": ..., "entity": ..., "entityType": ...,
 *    "expression": ..., "message": ..., "axiomType": ..., "axiom": ..., "rule": ...}
 *
 * "kind" is the simple class name of the OWLProfileViolation. "entity" is the
 * IRI when the violation names an entity or an IRI, and "expression" is the
 * text of whatever else it names. "message" is the sentence of the OWL API
 * about the violation. "axiom" is the axiom without its annotations. "rule" is
 * the rdfs:label of the axiom when it is a SWRL rule. The violations of the
 * EL, QL and RL profiles are counted, not listed.
 */
public class ProfileCheck {

    public static void main(String[] args) throws Exception {
        PrintStream out = new PrintStream(System.out, true, StandardCharsets.UTF_8);
        if (args.length < 2) {
            System.err.println("usage: ProfileCheck <name> <root file> [--local <file>]... [--ignore <iri>]...");
            System.exit(2);
        }
        String graph = args[0];
        File root = new File(args[1]);
        List<File> local = new ArrayList<File>();
        OWLOntologyLoaderConfiguration config = new OWLOntologyLoaderConfiguration();
        for (int i = 2; i + 1 < args.length; i += 2) {
            if (args[i].equals("--local")) {
                local.add(new File(args[i + 1]));
            } else if (args[i].equals("--ignore")) {
                config = config.addIgnoredImport(IRI.create(args[i + 1]));
            } else {
                System.err.println("unknown argument " + args[i]);
                System.exit(2);
            }
        }

        OWLOntologyManager manager = OWLManager.createOWLOntologyManager();
        for (File file : local) {
            OWLOntology ontology = manager.loadOntologyFromOntologyDocument(new FileDocumentSource(file), config);
            if (ontology.getOntologyID().getOntologyIRI() != null) {
                manager.addIRIMapper(new SimpleIRIMapper(ontology.getOntologyID().getOntologyIRI(), IRI.create(file)));
            }
        }
        OWLOntology ontology = manager.loadOntologyFromOntologyDocument(new FileDocumentSource(root), config);

        List<OWLOntology> closure = new ArrayList<OWLOntology>(ontology.getImportsClosure());
        closure.sort(Comparator.comparing(ProfileCheck::name));
        StringBuilder loaded = new StringBuilder();
        int axioms = 0;
        int logical = 0;
        for (OWLOntology member : closure) {
            loaded.append(loaded.length() == 0 ? "" : ", ").append(quote(name(member)));
            axioms += member.getAxiomCount();
            logical += member.getLogicalAxiomCount();
        }
        out.println("@@{\"graph\": " + quote(graph) + ", \"loaded\": [" + loaded + "], \"axioms\": " + axioms
                    + ", \"logicalAxioms\": " + logical + "}");

        OWLProfile[] profiles = {new OWL2DLProfile(), new OWL2ELProfile(), new OWL2QLProfile(),
                                 new OWL2RLProfile()};
        for (OWLProfile profile : profiles) {
            OWLProfileReport report = profile.checkOntology(ontology);
            out.println("@@{\"graph\": " + quote(graph) + ", \"profile\": " + quote(profile.getName())
                        + ", \"inProfile\": " + report.isInProfile()
                        + ", \"violations\": " + report.getViolations().size() + "}");
            if (!(profile instanceof OWL2DLProfile)) {
                continue;
            }
            for (OWLProfileViolation violation : report.getViolations()) {
                out.println("@@" + line(graph, violation));
            }
        }
    }

    static String name(OWLOntology ontology) {
        IRI iri = ontology.getOntologyID().getOntologyIRI();
        return iri == null ? "" : iri.toString();
    }

    /**
     * What the violation names. This OWL API has no common accessor for it:
     * each violation class has a getter of its own, for example getOWLClass().
     * So take the getters of the class, in the order of their names, and
     * prefer an entity, then an IRI, then any other OWL object.
     */
    static Object named(OWLProfileViolation violation) throws Exception {
        Method[] methods = violation.getClass().getDeclaredMethods();
        Arrays.sort(methods, Comparator.comparing(Method::getName));
        Object entity = null;
        Object iri = null;
        Object other = null;
        for (Method method : methods) {
            if (!method.getName().startsWith("get") || method.getName().equals("getAxiom")
                    || method.getParameterCount() != 0 || method.isSynthetic()) {
                continue;
            }
            Object value = method.invoke(violation);
            if (value instanceof OWLEntity && entity == null) {
                entity = value;
            } else if (value instanceof IRI && iri == null) {
                iri = value;
            } else if (value instanceof OWLObject && !(value instanceof OWLAxiom) && other == null) {
                other = value;
            }
        }
        return entity != null ? entity : iri != null ? iri : other;
    }

    static String line(String graph, OWLProfileViolation violation) throws Exception {
        Object named = named(violation);
        String entity = "";
        String entityType = "";
        String expression = "";
        if (named instanceof OWLEntity) {
            entity = ((OWLEntity) named).getIRI().toString();
            entityType = ((OWLEntity) named).getEntityType().getName();
        } else if (named instanceof IRI) {
            entity = named.toString();
            entityType = "IRI";
        } else if (named != null) {
            expression = named.toString();
        }
        // the sentence stands before the axiom, which toString() adds in square brackets
        String message = violation.toString();
        int cut = message.indexOf(" [");
        message = cut < 0 ? message : message.substring(0, cut);

        OWLAxiom axiom = violation.getAxiom();
        String rule = "";
        if (axiom instanceof SWRLRule) {
            for (OWLAnnotation annotation : axiom.getAnnotations()) {
                if (annotation.getProperty().isLabel() && annotation.getValue() instanceof OWLLiteral) {
                    rule = ((OWLLiteral) annotation.getValue()).getLiteral();
                }
            }
        }
        IRI ontology = violation.getOntologyID() == null ? null : violation.getOntologyID().getOntologyIRI();
        return "{\"graph\": " + quote(graph)
            + ", \"kind\": " + quote(violation.getClass().getSimpleName())
            + ", \"ontology\": " + quote(ontology == null ? "" : ontology.toString())
            + ", \"entity\": " + quote(entity)
            + ", \"entityType\": " + quote(entityType)
            + ", \"expression\": " + quote(expression)
            + ", \"message\": " + quote(message.trim())
            + ", \"axiomType\": " + quote(axiom == null ? "" : axiom.getAxiomType().getName())
            + ", \"axiom\": " + quote(axiom == null ? "" : axiom.getAxiomWithoutAnnotations().toString())
            + ", \"rule\": " + quote(rule) + "}";
    }

    static String quote(String text) {
        StringBuilder sb = new StringBuilder("\"");
        for (int i = 0; i < text.length(); i++) {
            char c = text.charAt(i);
            if (c == '"' || c == '\\') {
                sb.append('\\').append(c);
            } else if (c < 0x20) {
                sb.append(String.format("\\u%04x", (int) c));
            } else {
                sb.append(c);
            }
        }
        return sb.append('"').toString();
    }
}
